"""Convert both clients' Messages requests to the frozen Bailian Chat protocol."""
from collections import Counter
import json
import re
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

import protocol as p


def transport_details(exc):
    """Keep the underlying network cause without logging URLs, headers or response bodies."""
    info = {'transport': type(exc).__name__}
    reason = exc.reason if isinstance(exc, URLError) else exc
    if isinstance(reason, BaseException):
        info['reason_type'] = type(reason).__name__
        for field in ('errno', 'verify_code'):
            value = getattr(reason, field, None)
            if isinstance(value, int):
                info[field] = value
        if isinstance(reason, OSError):
            message = reason.strerror or str(reason)
        else:
            message = ''
    else:
        info['reason_type'] = type(reason).__name__
        message = str(reason)
    if message:
        # Log only the first line, stripping authentication data and URLs.
        message = re.split(r'[\r\n]', message, maxsplit=1)[0]
        message = re.sub(r'(?i)(authorization|api[-_ ]?key|bearer|sk-|https?://|[?@]).*', '[redacted]', message)
        info['reason'] = message[:200]
    return info


class RefuseRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def block_text(blocks):
    if isinstance(blocks, str):
        return blocks
    if not all(block['type'] == 'text' for block in blocks):
        raise ValueError('unexpected non-text content')
    return '\n'.join(block['text'] for block in blocks)


def messages(body):
    definitions = body.get('tools', [])
    names = {tool['name'] for tool in definitions}
    if not definitions or len(names) != len(definitions):
        raise ValueError('client did not expose a unique native tool set')
    tools = []
    for tool in definitions:
        if tool.get('input_schema', {}).get('type') != 'object':
            raise ValueError(f"unexpected server-side or non-object tool {tool['name']}")
        tools.append({'type': 'function', 'function': {
            'name': tool['name'], 'description': tool.get('description', ''),
            'parameters': tool['input_schema']}})
    system_blocks = body.get('system', [])
    if isinstance(system_blocks, list):
        system_blocks = [block for block in system_blocks
                         if not block.get('text', '').startswith('x-anthropic-billing-header:')]
    history = [{'role': 'system', 'content': block_text(system_blocks)}]
    for message in body['messages']:
        role, content = message['role'], message['content']
        if isinstance(content, str):
            history.append({'role': role, 'content': content})
            continue
        if role == 'assistant':
            text = []
            calls = []
            for block in content:
                kind = block['type']
                if kind == 'text':
                    text.append(block['text'])
                elif kind == 'tool_use':
                    name = block['name']
                    if name not in names or not isinstance(block['input'], dict):
                        raise ValueError('invalid tool history')
                    calls.append({'id': block['id'], 'type': 'function', 'function': {
                        'name': name, 'arguments': json.dumps(block['input'], ensure_ascii=False, separators=(',', ':'))}})
                else:
                    raise ValueError(f'unexpected assistant block {kind}')
            row = {'role': role, 'content': '\n'.join(text)}
            if calls:
                row['tool_calls'] = calls
            history.append(row)
        elif role == 'user':
            text = []
            for block in content:
                if block['type'] == 'tool_result':
                    if text:
                        history.append({'role': 'user', 'content': '\n'.join(text)})
                        text = []
                    history.append({'role': 'tool', 'tool_call_id': block['tool_use_id'],
                                    'content': block_text(block.get('content', []))})
                elif block['type'] == 'text':
                    text.append(block['text'])
                else:
                    raise ValueError(f"unexpected user block {block['type']}")
            if text:
                history.append({'role': 'user', 'content': '\n'.join(text)})
        else:
            raise ValueError(f'unexpected role {role}')
    return history, tools, names


def client_bytes(history, tools, prompt):
    """Account for the immutable native wrapper once, retaining the complete public prompt."""
    if [entry['role'] for entry in history[:2]] != ['system','user']:
        raise ValueError('no fixed native prefix')
    user=history[1]['content']
    if not prompt or not user.endswith(prompt) or user.count(prompt)!=1:
        raise ValueError('task boundary changed')
    prefix=user[:-len(prompt)]
    if prefix and not (prefix.startswith('<system-reminder>') and prefix.rstrip().endswith('</system-reminder>')):
        raise ValueError('unexpected metadata outside task')
    before=len(p.canonical({'messages':history[:2],'tools':tools}))
    kept=len(p.canonical({'messages':[{'role':'user','content':prompt}]}))
    if not 0 < before-kept <=32768:
        raise ValueError('native overhead outside measured bounds')
    return before-kept


def compact(history, tools, budget, used, credit=0):
    # Apply the same cap and complete-turn removal rule to both native harnesses.
    groups = []
    for row in history:
        if row['role'] == 'tool':
            if not groups or groups[-1][0]['role'] != 'assistant':
                raise ValueError('orphan tool result')
            groups[-1].append(row)
        else:
            groups.append([row])
    latest = next((group for group in reversed(groups) if group[0]['role'] == 'assistant'), None)
    dropped = 0
    while True:
        window = [row for group in groups for row in group]
        size = len(p.canonical({'messages': window, 'tools': tools}))
        if size-credit <= budget['context_bytes'] and size-credit + used <= budget['input_bytes']:
            return window, size, dropped
        removable = next((i for i, group in enumerate(groups)
                          if group is not latest and group[0]['role'] == 'assistant'
                          and not any(call['function']['name'].lower() == 'read'
                                      for call in group[0].get('tool_calls', []))), None)
        if removable is None:
            return None, size, dropped
        groups.pop(removable)
        dropped += 1


def streaming(result):
    events = []

    def emit(kind, **fields):
        events.append(b'event: ' + kind.encode() + b'\ndata: ' + p.canonical({'type': kind, **fields}) + b'\n\n')

    usage = result['usage']
    emit('message_start', message={**result, 'content': [], 'stop_reason': None,
                                   'usage': {**usage, 'output_tokens': 0}})
    for index, block in enumerate(result['content']):
        if block['type'] == 'tool_use':
            emit('content_block_start', index=index, content_block={**block, 'input': {}})
            emit('content_block_delta', index=index, delta={'type': 'input_json_delta',
                 'partial_json': p.canonical(block['input']).decode()})
        else:
            emit('content_block_start', index=index, content_block={**block, 'text': ''})
            emit('content_block_delta', index=index, delta={'type': 'text_delta', 'text': block['text']})
        emit('content_block_stop', index=index)
    emit('message_delta', delta={'stop_reason': result['stop_reason'], 'stop_sequence': None},
         usage={'output_tokens': usage['output_tokens']})
    emit('message_stop')
    return b''.join(events)


class Gateway:
    def __init__(self, job, spec, endpoint, key):
        self.job = job
        self.spec = spec
        self.budget = job['budget']
        self.shared = job['shared']
        self.endpoint = endpoint
        self.key = key
        self.stats = Counter()
        self.calls = []
        self.stop = None
        self.reason = None
        self.opener = build_opener(RefuseRedirect())
        self.lock = threading.Lock()
        self.usage_unknown = False

    def remaining(self):
        return max(0, (self.spec['until'] - time.time_ns() // 1000000) / 1000)

    def fail(self, state, reason):
        self.stop, self.reason = state, reason
        return 400, {'type': 'error', 'error': {
            'type': 'invalid_request_error', 'message': f'Workbook benchmark: {state}'}}

    def request(self, body):
        with self.lock:
            try:
                return self.forward(body)
            except (ValueError, TypeError, KeyError, OSError) as exc:
                return self.fail('environment_error', str(exc)[:240])

    def forward(self, body):
        stats, cap, job = self.stats, self.budget, self.job
        model = job['model']
        if body.get('model') != model:
            raise ValueError(f"unexpected client model {body.get('model')}")
        if self.stop:
            return self.fail(self.stop, self.reason)
        if not self.remaining():
            return self.fail('deadline', 'task_wall_time')
        if stats['turns'] >= cap['turns']:
            return self.fail('turn_limit', 'model_replies')
        if stats['tools'] >= cap['tools']:
            return self.fail('tool_limit', 'tool_calls')
        left = min(cap['max_output'], cap['output_total'] - stats['output_tokens'])
        if left <= 0:
            return self.fail('output_limit', 'cumulative_output')
        history, tools, aliases = messages(body)
        if not any(row['role'] == 'user' and self.spec['prompt'] in row['content'] for row in history):
            raise ValueError('original task prompt missing from client history')
        if self.calls and self.calls[-1].get('admitted'):
            received = {row['tool_call_id'] for row in history if row['role'] == 'tool'}
            if any(call['id'] not in received for call in self.calls[-1]['admitted']):
                raise ValueError('client called model without the admitted tool results')
        prefix_hash=p.digest({'messages':history[:2],'tools':tools})
        if not self.calls:
            self.prefix_hash = prefix_hash
            self.fixed_bytes = client_bytes(history,tools,self.spec['prompt'])
        elif prefix_hash!=self.prefix_hash:
            raise ValueError('client prefix changed')
        window, size, dropped = compact(history, tools, cap, stats['input_bytes'],self.fixed_bytes)
        if window is not None:
            assert size-self.fixed_bytes <= cap['context_bytes'] and size-self.fixed_bytes+stats['input_bytes']<=cap['input_bytes']

        if window is None:
            return self.fail('context_limit', 'workbook_context_budget')
        request = {'model': model, 'temperature': self.shared['temperature'], 'enable_thinking': False,
                   'stream': False, 'max_tokens': left, 'messages': window, 'tools': tools, 'tool_choice': 'auto'}
        event = {'turn': stats['turns'] + 1, 'request': request, 'client_stream': bool(body.get('stream')),
                 'context_bytes': size, 'dropped_groups': dropped,
                 'native_overhead_bytes': self.fixed_bytes, 'task_context_bytes': size-self.fixed_bytes, 'http_status': []}
        self.calls.append(event)
        stats['input_bytes'] += size-self.fixed_bytes
        stats['peak_bytes'] = max(stats['peak_bytes'], size-self.fixed_bytes)
        stats['dropped_groups'] += dropped
        response = self.upstream(request, event)
        if response is None:
            return self.fail(self.stop, self.reason)
        stats['turns'] += 1
        usage, choice = response['usage'], response['choices'][0]
        sent, generated = usage['prompt_tokens'], usage['completion_tokens']
        if response.get('model') != model or not all(type(x) is int and x >= 0 for x in (sent, generated)):
            return self.fail('provider_error', 'unexpected model or usage')
        stats['input_tokens'] += sent
        stats['output_tokens'] += generated
        end, msg = choice['finish_reason'], choice['message']
        event.update(usage=usage, response_model=response['model'], response_id=response.get('id'),
                     finish=end, output=msg)
        if msg.get('reasoning_content') or (usage.get('completion_tokens_details') or {}).get('reasoning_tokens', 0):
            return self.fail('provider_error', 'thinking active despite explicit false')
        if usage.get('total_tokens') != sent + generated or generated > left + (end == 'length') or sent + generated > self.shared['provider_context_tokens']:
            return self.fail('provider_error', 'provider token limit mismatch')
        if end == 'length':
            return self.fail('output_limit', 'max_tokens')
        if end == 'content_filter':
            return self.fail('policy_blocked', 'content_filter')
        if msg.get('refusal'):
            return self.fail('model_refusal', 'explicit_refusal')
        if end not in ('stop', 'tool_calls'):
            return self.fail('provider_error', f'unexpected finish reason {end}')
        if not self.remaining():
            return self.fail('deadline', 'model_response_after_deadline')
        tool_calls = msg.get('tool_calls') or []
        if stats['tools'] + len(tool_calls) > cap['tools']:
            return self.fail('tool_limit', 'multi_call_admission')
        blocks = [{'type': 'text', 'text': msg['content']}] if msg.get('content') else []
        admitted = []
        for call in tool_calls:
            name = call['function']['name']
            try:
                arguments = json.loads(call['function']['arguments'])
                if not isinstance(arguments, dict) or name not in aliases:
                    raise ValueError('expected workbook tool with object arguments')
            except (ValueError, TypeError):
                return self.fail('invalid_output', 'model_tool_arguments')
            admitted.append({'id': call['id'], 'name': name, 'arguments': arguments})
            blocks.append({'type': 'tool_use', 'name': name, 'id': call['id'], 'input': arguments})
        stats['tools'] += len(admitted)
        event['admitted'] = admitted
        return 200, {'type': 'message', 'id': response.get('id') or f"msg_{stats['turns']}",
                     'model': model, 'role': 'assistant', 'content': blocks, 'stop_sequence': None,
                     'stop_reason': 'tool_use' if admitted else 'end_turn',
                     'usage': {'input_tokens': sent, 'output_tokens': generated}}

    def replay(self):
        delay = self.shared['retry_wait_ms'] / 1000
        if self.stats['retries'] >= self.shared['retries_429'] or self.remaining() <= delay:
            return False
        self.stats['retries'] += 1
        time.sleep(delay)
        return True

    def upstream(self, body, event):
        stats, settings = self.stats, self.shared
        while self.remaining():
            if stats['input_tokens'] + stats['output_tokens'] >= self.job['token_left']:
                self.fail('interrupted', 'batch_token_guard')
                return None
            if stats['http_requests'] >= self.job['http_left']:
                self.fail('interrupted', 'batch_http_cap')
                return None
            call = Request(self.endpoint, data=p.canonical(body), headers={
                'Content-Type': 'application/json', 'Authorization': 'Bearer ' + self.key})
            stats['http_requests'] += 1
            started = time.monotonic()
            timeout = min(self.remaining(), settings['http_timeout_ms'] / 1000)
            stage = 'open'
            try:
                with self.opener.open(call, timeout=timeout) as response:
                    stage = 'read_response'
                    event['http_status'].append(response.status)
                    return json.load(response)
            except HTTPError as exc:
                error_body = exc.read()
                try:
                    code = str((json.loads(error_body).get('error') or {}).get('code') or '')[:96]
                except (TypeError, ValueError):
                    code = ''
                event['http_status'].append({'status': exc.code, 'code': code,
                                             'request_id': exc.headers.get('x-request-id')})
                if exc.code in (429, 502, 503, 504) and self.replay():
                    continue
                if re.search(r'data_inspection|content[_-]?filter|inappropriate', code, re.I):
                    self.fail('policy_blocked', code)
                else:
                    self.fail('provider_error', f'HTTP {exc.code} {code}')
                return None
            except (TimeoutError, URLError, OSError, json.JSONDecodeError) as exc:
                self.usage_unknown = True
                event['http_status'].append({
                    **transport_details(exc), 'stage': stage, 'failed_at_unix_ms': time.time_ns() // 1000000,
                    'elapsed_ms': round((time.monotonic() - started) * 1000),
                    'timeout_ms': round(timeout * 1000),
                    'proxy_tunnel': bool(call.has_proxy() or getattr(call, '_tunnel_host', None)),
                })
                if isinstance(exc, (TimeoutError, URLError, ConnectionError)) and self.replay():
                    continue
                if self.remaining():
                    self.fail('provider_error', type(exc).__name__)
                else:
                    self.fail('deadline', 'model_response_timeout')
                return None
        self.fail('deadline', 'task_wall_time')
        return None
