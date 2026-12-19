import assert from 'node:assert/strict';
import test from 'node:test';
import { compact } from '../src/budget.mjs';
import { deliveryFeedback } from '../src/workbook-delivery-feedback.mjs';
import { dispatchWorkbook } from '../src/workbook-dispatch.mjs';
import { solve } from '../src/xlsx-agent.mjs';

const model = 'deepseek-v4.1-flash-1017';
const caps = { turns: 25, tools: 25, max_output: 32, output_total: 800, context_bytes: 6000, input_bytes: 60000, seconds: 900 };
const shared = { calc_timeout_ms: 500, http_timeout_ms: 500, provider_context_tokens: 8192, tool_execution: 'sequential', tool_choice: 'auto' };
const bash = command => ['bash', { command }];
const recalculate = ['recalculate', {}];
const submit = ['submit', {}];
const toolReply = text => ({ content: [{ type: 'text', text }] });

test('a truncated stream replays the same request once within existing limits', async () => {
  const truncated = {status:200,retryable:true,payload:{error:{code:'incomplete_response_envelope'}}};
  const completed = {status:200,payload:{choices:[{finish_reason:'stop'}]}};
  const limits = {http_timeout_ms:100,retries_429:1,retry_wait_ms:0};
  const calls = [];
  const body = {model};
  const log = {http:[]};
  const stats = {http_requests:0,retries:0,input_tokens:0,output_tokens:0};
  const accepted = await dispatchWorkbook(async request => {
    calls.push(request);
    return calls.length === 1 ? truncated : completed;
  },body,limits,()=>100,stats,log,2,100);
  assert.equal(accepted,completed.payload);
  assert.deepEqual(calls,[body,body]);
  assert.equal(stats.retries,1);
  assert.equal(log.http[0].replay_reason,'incomplete_response_envelope');

  let rejected = 0;
  await assert.rejects(dispatchWorkbook(async () => {
    rejected++;
    return {status:200,payload:{error:{code:'unexpected_model'}}};
  },body,limits,()=>100,{http_requests:0,retries:0,input_tokens:0,output_tokens:0},{http:[]},2,100),
  /unexpected_model/);
  assert.equal(rejected,1);
});

async function play(actions, { draft = null, capsOverride = {}, recover = true, preview = false } = {}) {
  let submitted = null;
  const bodies = [];
  const feedback = recover ? deliveryFeedback(() => draft) : undefined;
  const session = {
    prompt: 'read the workbook and submit', sys: 'workbook assistant',
    feedback,
    get result() { return submitted; },
    tools: [
      { name: 'bash', description: 'run', parameters: { type: 'object' },
        execute: async (_id, args) => {
          if (args.command === 'save') draft = 'new workbook';
          if (args.command === 'revise') draft = 'revised workbook';
          return toolReply(args.command);
        } },
      { name: 'recalculate', description: 'recalculate', parameters: { type: 'object' },
        execute: async () => {
          assert.ok(draft);
          const base = toolReply('recalculated');
          return preview ? { ...base, details: { review_preview: true } } : base;
        } },
      { name: 'submit', description: 'submit', parameters: { type: 'object' },
        execute: async () => {
          if (feedback && !feedback.canSubmit()) throw Error('review required');
          assert.ok(draft);
          submitted = { answer: draft };
          return { ...toolReply('submitted'), terminate: true };
        } },
    ],
  };
  const run = await solve({ task: { id: 'demo' }, mode: 'general', model, budget: { ...caps, ...capsOverride }, shared, trace: true },
    async body => {
      bodies.push(body);
      const action = actions[bodies.length - 1];
      assert.notEqual(action, undefined);
      const [name, args] = action ?? [];
      const message = action ? { tool_calls: [{ id: 'tool-' + bodies.length, function: { name, arguments: JSON.stringify(args) } }] }
        : { content: 'finished' };
      return { status: 200, payload: { model, usage: { prompt_tokens: 3, completion_tokens: 2, total_tokens: 5 },
        choices: [{ message, finish_reason: action ? 'tool_calls' : 'stop' }] } };
    }, () => session);
  return { ...run, bodies };
}

test('feedback stays after the triggering tool response when earlier turns are compacted', () => {
  const initial = { role: 'user', content: 'initial' };
  const feedback = { role: 'user', content: 'delivery feedback' };
  const old = { role: 'assistant', content: 'x'.repeat(450) };
  const latest = { role: 'assistant', tool_calls: [{ id: 'recent', function: { name: 'bash' } }] };
  const receipt = { role: 'tool', tool_call_id: 'recent', content: 'result' };
  const { list, dropped } = compact([initial, old, latest, receipt, feedback], [], { context_bytes: 350, input_bytes: 5000 }, 0);
  assert.deepEqual(list, [initial, latest, receipt, feedback]);
  assert.equal(dropped.length, 1);
});

test('repeated reads receive one intervention, with a free rewrite and rescore before voluntary submit', async () => {
  const { row, trail, bodies } = await play([bash('read'), bash('read'), bash('read'), bash('save'),
    recalculate, bash('inspect'), bash('revise'), recalculate, submit]);
  assert.equal(row.state, 'submitted');
  assert.equal(trail.delivery_feedback.reason, 'repeated_tool_call');
  assert.equal(trail.delivery_feedback.after_turn, 3);
  assert.equal(bodies[3].messages.at(-1).content, trail.delivery_feedback.text);
  assert.equal(bodies[3].messages.at(-2).role, 'tool');
  assert.equal(bodies.at(-1).messages.filter(m => m.content === trail.delivery_feedback.text).length, 1);
  assert.equal(bodies.at(-1).tool_choice, 'auto');
  assert.deepEqual(trail.delivery_review.recalculated_turns, [5, 8]);
  assert.deepEqual(trail.delivery_review.changed_after_review, [7]);
  assert.equal(row.result.answer, 'revised workbook');
  assert.equal(row.turns, 9);
});

test('a text-only stop first recovers to recalculation and later to actual submission', async () => {
  const { row, trail } = await play([null, recalculate, bash('inspect'), bash('revise'), null, submit], { draft: 'already saved' });
  assert.equal(row.state, 'submitted');
  assert.equal(trail.delivery_feedback.reason, 'saved_without_review');
  assert.equal(trail.calls[1].selected_tool, 'recalculate');
  assert.equal(trail.calls[2].selected_tool, undefined);
  assert.equal(trail.calls[3].selected_tool, undefined);
  assert.equal(trail.calls.at(-1).selected_tool, 'submit');
  assert.equal(trail.calls.at(-1).selection_reason, 'stopped_after_review');
  assert.equal(trail.events.filter(e => e.type === 'tool_execution_start' && e.tool === 'submit').length, 1);
});

test('an unchanged no-draft loop gets at most one follow-up without forcing submission', async () => {
  const {row, trail} = await play([...Array(9).fill(bash('read')), bash('save'), recalculate,
    bash('inspect'), bash('check'), submit]);
  assert.equal(row.state, 'submitted');
  assert.deepEqual(trail.delivery_feedback_history.map(({reason, after_turn}) => [reason, after_turn]),
    [['repeated_tool_call', 3], ['repeated_read_after_feedback', 6]]);
  assert.equal(trail.calls.some(call => call.selected_tool === 'submit'), false);
});

test('voluntary submission before review or correction time is deferred', async () => {
  const { row, trail } = await play([bash('save'), submit, recalculate, submit, bash('inspect'), bash('revise'), submit]);
  assert.equal(row.state, 'submitted');
  assert.equal(row.result.answer, 'revised workbook');
  const requests = trail.events.filter(e => e.type === 'tool_execution_end' && e.tool === 'submit');
  assert.deepEqual(requests.map(r => r.error), [true, true, false]);
});

test('a quiet draft receives enough free review turns before stalled submission', async () => {
  const { row, trail } = await play([bash('save'), recalculate, ...Array(6).fill(bash('inspect')), submit]);
  assert.equal(row.state, 'submitted');
  assert.equal(trail.calls.at(-1).selected_tool, 'submit');
  assert.equal(trail.calls.at(-1).selection_reason, 'stalled_after_review');
  assert.equal(trail.delivery_review.review_turns_before_end, 6);
});

test('the deadline guard submits only after review opportunities have elapsed', async () => {
  const { row, trail } = await play([bash('save'), recalculate, bash('inspect'), bash('revise'), bash('check'), submit],
    { capsOverride: { turns: 7 } });
  assert.equal(row.state, 'submitted');
  assert.equal(row.turns, 6);
  assert.equal(trail.calls.at(-1).selection_reason, 'approaching_budget_limit');
  assert.deepEqual(trail.delivery_review.changed_after_review, [4]);
});

test('an eight-round run can still edit and submit after a complete turn-six review preview', async () => {
  const { row, trail, bodies } = await play([bash('one'), bash('two'), bash('three'), bash('four'), bash('save'),
    recalculate, bash('revise'), submit], { capsOverride: { turns: 8, tools: 10 }, preview: true });
  assert.equal(row.state, 'submitted');
  assert.equal(row.turns, 8);
  assert.equal(row.result.answer, 'revised workbook');
  assert.equal(bodies[6].tool_choice, 'auto');
  assert.equal(trail.delivery_review.required_review_turns, 1);
  assert.equal(trail.delivery_review.compact_review_turn, 6);
  assert.deepEqual(trail.delivery_review.changed_after_review, [7]);
  assert.equal(trail.calls.at(-1).selected_tool, 'submit');
});

test('an eight-round run without a complete preview keeps the original review gate', async () => {
  const { row, trail } = await play([bash('one'), bash('two'), bash('three'), bash('four'), bash('save'),
    recalculate, bash('inspect'), submit], { capsOverride: { turns: 8, tools: 10 } });
  assert.equal(row.state, 'turn_limit');
  assert.equal(trail.delivery_review.required_review_turns, 2);
  assert.equal(trail.delivery_review.compact_review_turn, undefined);
  assert.equal(trail.events.find(e => e.type === 'tool_execution_end' && e.tool === 'submit').error, true);
});

test('a roomy successful recalc cannot use a preview to shorten the review window', async () => {
  const { row, trail } = await play([bash('save'), recalculate, bash('inspect'), submit, bash('revise'), submit],
    { preview: true });
  assert.equal(row.state, 'submitted');
  assert.equal(trail.delivery_review.required_review_turns, 2);
  assert.equal(trail.delivery_review.compact_review_turn, undefined);
  assert.equal(trail.events.find(e => e.type === 'tool_execution_end' && e.tool === 'submit').error, true);
});

test('feedback adds no request beyond the original round cap or hard time limit', async () => {
  const capped = await play([bash('read'), bash('read'), bash('read'), bash('save'), recalculate], { capsOverride: { turns: 5 } });
  assert.equal(capped.row.state, 'turn_limit');
  assert.equal(capped.bodies.length, 5);
  assert.equal(capped.trail.calls.at(-1).selected_tool, 'recalculate');
  assert.equal(capped.trail.delivery_feedback.after_turn, 3);
  const expired = await play([], { capsOverride: { seconds: 0 } });
  assert.equal(expired.row.state, 'deadline');
  assert.equal(expired.bodies.length, 0);
  assert.equal(expired.trail.delivery_feedback, undefined);
});

test('an unassisted text-only completion with a draft remains unsubmitted', async () => {
  const { row, trail } = await play([null], { recover: false, draft: 'already saved' });
  assert.equal(row.state, 'no_submission');
  assert.equal(trail.delivery_feedback, undefined);
});
