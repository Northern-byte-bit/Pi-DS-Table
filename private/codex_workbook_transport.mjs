// Adapt the frozen Pi workbook transport seam to the installed Pi Codex provider.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { stream } from '@earendil-works/pi-ai/api/openai-codex-responses';

const baseUrl = 'https://chatgpt.com/backend-api';
const allowed = new Set(['gpt-5.6-luna', 'gpt-5.6-sol', 'gpt-6.1-sol', 'gpt-6.2-sol']);

function credentials() {
  const file = path.join(os.homedir(), '.codex', 'auth.json');
  const data = JSON.parse(fs.readFileSync(file, 'utf8'));
  const token = data.tokens?.access_token;
  if (data.auth_mode !== 'chatgpt' || typeof token !== 'string' || !token) {
    throw new Error('Codex ChatGPT login required');
  }
  return token;
}

function nativeInput(messages) {
  return messages.flatMap(msg => {
    if (msg.role === 'tool') {
      return [{ type: 'function_call_output', call_id: msg.tool_call_id, output: msg.content }];
    }
    if (msg.role === 'assistant') {
      const parts = msg.content ? [{ role: 'assistant', content: [{ type: 'output_text', text: msg.content }] }] : [];
      return parts.concat((msg.tool_calls ?? []).map(call => ({ type: 'function_call', call_id: call.id,
        name: call.function.name, arguments: call.function.arguments })));
    }
    return [{ role: msg.role === 'system' ? 'developer' : msg.role, content: msg.content }];
  });
}

function observeSSE(response, seen) {
  const decoder = new TextDecoder();
  let partial = '';
  function line(value) {
    if (!value.startsWith('data: ') || value.slice(6).trim() === '[DONE]') return;
    let event;
    try { event = JSON.parse(value.slice(6)); } catch { return; }
    if (event.response?.model) seen.model = event.response.model;
    if (event.type === 'response.completed' || event.type === 'response.incomplete' || event.type === 'response.failed') {
      seen.final = event.response;
    }
    if (event.type === 'error') seen.error = event.error ?? event;
  }
  const body = response.body.pipeThrough(new TransformStream({
    transform(chunk, controller) {
      partial += decoder.decode(chunk, { stream: true });
      for (let index; (index = partial.indexOf('\n')) >= 0;) {
        line(partial.slice(0, index));
        partial = partial.slice(index + 1);
      }
      controller.enqueue(chunk);
    },
    flush() { line(partial + decoder.decode()); },
  }));
  return new Response(body, { status: response.status, headers: response.headers });
}

function errorPayload(data, fallback) {
  const error = data?.error ?? data ?? {};
  return { error: { code: typeof error.code === 'string' ? error.code : fallback,
    message: typeof error.message === 'string' ? error.message.slice(0, 300) : '' } };
}

function normalized(seen, body, message, status, request_id) {
  const final = seen.final;
  if (!final || seen.model !== body.model) {
    const retryable = !final && !seen.error && (!seen.model || seen.model === body.model);
    return { status, request_id, retryable, payload: errorPayload(seen.error ?? final?.error,
      seen.model && seen.model !== body.model ? 'unexpected_model' : 'incomplete_response_envelope') };
  }
  const u = final.usage;
  if (![u?.input_tokens, u?.output_tokens, u?.total_tokens].every(x => Number.isSafeInteger(x) && x >= 0) ||
      u.total_tokens !== u.input_tokens + u.output_tokens) {
    return { status, request_id, payload: errorPayload(null, 'invalid_usage') };
  }
  const usage = { prompt_tokens: u.input_tokens, completion_tokens: u.output_tokens, total_tokens: u.total_tokens,
    prompt_tokens_details: { cached_tokens: u.input_tokens_details?.cached_tokens ?? 0 },
    completion_tokens_details: { reasoning_tokens: u.output_tokens_details?.reasoning_tokens ?? 0 } };
  if (final.status === 'failed') return { status, request_id, payload: { ...errorPayload(final.error, 'response_failed'), usage } };
  const calls = [], texts = [], refusals = [];
  for (const item of final.output ?? []) {
    if (item.type === 'function_call') {
      calls.push({ id: item.call_id, type: 'function', function: { name: item.name, arguments: item.arguments } });
    }
    if (item.type === 'message') for (const part of item.content ?? []) {
      if (part.type === 'output_text') texts.push(part.text);
      if (part.type === 'refusal') refusals.push(part.refusal);
    }
  }
  let finish = calls.length ? 'tool_calls' : 'stop';
  if (final.status === 'incomplete') {
    const reason = final.incomplete_details?.reason;
    if (reason === 'max_output_tokens') finish = 'length';
    else if (reason === 'content_filter') finish = 'content_filter';
    else return { status, request_id, payload: { ...errorPayload(null, 'response_incomplete'), usage } };
  } else if (final.status !== 'completed' || (message.stopReason === 'error' && !refusals.length)) {
    return { status, request_id, payload: { ...errorPayload(null, 'response_not_completed'), usage } };
  }
  return { status, request_id, payload: { id: final.id, model: seen.model, usage, choices: [{ finish_reason: finish,
    message: { content: texts.join('\n'), ...(calls.length ? { tool_calls: calls } : {}),
      ...(refusals.length ? { refusal: refusals.join('\n') } : {}) } }] } };
}

export function codexWorkbookSend(effort) {
  if (effort !== 'low') throw new Error('Frozen comparison uses low reasoning effort');
  const apiKey = credentials();
  return async (body, timeout) => {
    if (!allowed.has(body.model)) throw new Error('Unapproved model ID');
    const model = { id: body.model, name: body.model, api: 'openai-codex-responses', provider: 'openai-codex', baseUrl,
      reasoning: true, input: ['text'], cost: { input: 0, output: 0, cacheRead: 0, cacheWrite: 0 },
      contextWindow: 272000, maxTokens: body.max_tokens };
    const seen = {};
    let status, requestID, failure, networkError;
    const signal = AbortSignal.timeout(timeout);
    const capture = async (url, options) => {
      let res;
      try { res = await fetch(url, { ...options, redirect: 'error' }); }
      catch (error) { networkError = error; throw error; }
      status = res.status;
      requestID = res.headers.get('x-request-id');
      if (!res.ok) {
        try { failure = await res.clone().json(); } catch { failure = {}; }
        return res;
      }
      return res.body ? observeSSE(res, seen) : res;
    };
    const tools = (body.tools ?? []).map(entry => ({ type: 'function', ...entry.function, strict: false }));
    const choice = typeof body.tool_choice === 'object' ? { type: 'function', name: body.tool_choice.function.name } : (body.tool_choice ?? 'auto');
    // Use the installed provider for authentication and SSE. Preserve the workbook worker's transcript and tool schema.
    const call = stream(model, { messages: [{ role: 'user', content: '', timestamp: 0 }] }, {
      apiKey, fetch: capture, signal, timeoutMs: timeout, maxRetries: 0, transport: 'sse',
      maxTokens: body.max_tokens, reasoningEffort: effort, reasoningSummary: 'auto',
      onPayload: payload => ({ ...payload, input: nativeInput(body.messages), tools, tool_choice: choice }),
    });
    const output = await call.result();
    if (signal.aborted) throw new DOMException('Codex response deadline', 'TimeoutError');
    if (networkError) throw networkError;
    if (status === undefined) throw new Error('Codex provider emitted no HTTP status');
    if (status !== 200) return { status, request_id: requestID, payload: errorPayload(failure, 'codex_http_error') };
    return normalized(seen, body, output, status, requestID);
  };
}
