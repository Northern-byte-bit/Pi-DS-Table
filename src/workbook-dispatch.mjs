import { dispatch, Stop } from './budget.mjs';

const recoverableTransport = new Set(['ECONNRESET', 'ETIMEDOUT', 'EAI_AGAIN', 'UND_ERR_SOCKET',
  'UND_ERR_CONNECT_TIMEOUT', 'UND_ERR_HEADERS_TIMEOUT', 'UND_ERR_BODY_TIMEOUT', 'TIMEOUT']);
const recoverableStatus = new Set([502, 503, 504]);

function safeTransportCode(error) {
  if (error?.name === 'TimeoutError') return 'TIMEOUT';
  const code = error?.cause?.code ?? error?.code;
  if (typeof code === 'string' && /^[A-Z][A-Z_0-9]+$/.test(code) && code.length <= 48) return code;
  return error?.name === 'SyntaxError' ? 'RESPONSE_PARSE' : 'NO_STATUS_NO_CODE';
}

export async function dispatchWorkbook(send,body,shared,remaining,stats,log,httpLeft,tokenLeft) {
  const observed = async (payload,timeout) => {
    const event = log.http.at(-1);
    try {
      const response = await send(payload,timeout);
      if (response.retryable === true) event.retryable = true;
      return response;
    } catch (error) {
      event.transport_code = safeTransportCode(error);
      throw error;
    }
  };
  // Let this wrapper budget both 429 and transport replays at the same boundary.
  const noInnerReplay = { ...shared, retries_429: 0 };
  for (;;) {
    if (stats.input_tokens + stats.output_tokens >= tokenLeft) {
      throw new Stop('interrupted','batch_token_guard');
    }
    try {
      return await dispatch(observed,body,noInnerReplay,remaining,stats,log,httpLeft);
    } catch (error) {
      const event = log.http.at(-1);
      // Share the original single replay allowance with 429 and keep the
      // original wall deadline, request body, and global request ceiling.
      const transient = recoverableTransport.has(event?.transport_code) || recoverableStatus.has(event?.status)
        || event?.action === 'rate' || (event?.retryable && event.code === 'incomplete_response_envelope');
      if (!(error instanceof Stop) || error.state !== 'provider_error' || !transient
          || stats.retries >= shared.retries_429 || stats.http_requests >= httpLeft
          || remaining() <= shared.retry_wait_ms
          || stats.input_tokens + stats.output_tokens >= tokenLeft) throw error;
      event.replay_reason = event.transport_code ?? (event.retryable ? event.code : 'HTTP_' + event.status);
      stats.retries++;
      await new Promise(resolve => setTimeout(resolve,shared.retry_wait_ms));
    }
  }
}
