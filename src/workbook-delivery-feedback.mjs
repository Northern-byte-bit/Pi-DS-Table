import { hash } from './budget.mjs';

const identicalTurnsLimit = 3;
const draftReviewQuietTurns = 3;
const draftStallTurns = 12;
const noDraftTurns = 12;
const freeReviewTurns = 2;
const loopReviewTurns = 6;

// Checks progress, not workbook contents or business correctness.
export function deliveryFeedback(draftVersion) {
  let previousCall, repeated = 0;
  let previousDraft, quiet = 0, completed = 0;
  let firstNoticeTurn, retriedNoDraft = false, queued, recalculateUsed = false, submitUsed = false;
  let requiredReviewTurns = freeReviewTurns, previewTurn;
  const recalculations = [], revisions = [];
  const reviewTurns = () => recalculations.length ? completed - recalculations[0] : 0;
  const canSubmit = () => recalculations.length > 0 && reviewTurns() >= requiredReviewTurns;

  return {
    afterTurn(turn, { number, turnsLeft, toolsLeft, millisLeft }) {
      completed = number;
      const calls = turn.message.content.filter(block => block.type === 'toolCall');
      const signature = calls.length && hash(calls.map(call => [call.name, call.arguments]));
      repeated = signature && signature === previousCall ? repeated + 1 : Number(Boolean(signature));
      previousCall = signature;

      const draft = draftVersion();
      if (draft && draft !== previousDraft && recalculations.length) revisions.push(number);
      quiet = draft && draft === previousDraft ? quiet + 1 : 0;
      previousDraft = draft;
      const recalculated = turn.toolResults.filter(result => result.toolName === 'recalculate' && !result.isError);
      if (draft && recalculated.length) {
        if (!recalculations.length) {
          repeated = 0;
          // A complete preview replaces the separate read round. A free edit round still comes first.
          if (Math.min(turnsLeft, toolsLeft) === 2 && recalculated.some(result => result.details?.review_preview === true)) {
            requiredReviewTurns = 1;
            previewTurn = number;
          }
        }
        recalculations.push(number);
      }

      const repeatedCalls = repeated >= identicalTurnsLimit;
      const wouldStop = calls.length === 0;
      const nearingReviewDeadline = turnsLeft <= 7 || toolsLeft <= 7 || millisLeft <= 75_000;
      const nearlyDone = turnsLeft <= 2 || toolsLeft <= 2 || millisLeft <= 30_000;
      let note;

      if (!firstNoticeTurn && !draft && (repeatedCalls || wouldStop || number >= noDraftTurns || nearlyDone)) {
        const reason = repeatedCalls ? 'repeated_tool_call' : wouldStop ? 'stopped_without_workbook' : 'no_workbook_progress';
        note = { reason, text: '交付反馈：目前没有改写后的 /work/output.xlsx。停止重复读取，用已经确认的资料写出编辑稿。按题目要求填入结果并保留需要保护的内容。需要联动的计算引用源表。保存后调用 recalculate，用 book=review 核对关键结果，再根据需要修正并提交。' };
      } else if (!draft && !retriedNoDraft && repeatedCalls && number - firstNoticeTurn >= identicalTurnsLimit) {
        retriedNoDraft = true;
        note = { reason: 'repeated_read_after_feedback', text: '同一个工具调用仍在重复，工作簿尚未写出。下一步请执行包含写入并保存 /work/output.xlsx 的命令。用已取得的资料和题面要求写出可复算结果，然后核对编辑稿。' };
      }

      if (draft && !recalculations.length && (quiet >= draftReviewQuietTurns || repeatedCalls || wouldStop || nearingReviewDeadline)) {
        if (!firstNoticeTurn) {
          note = { reason: 'saved_without_review', text: '交付反馈：改写后的 /work/output.xlsx 已保存。请调用 recalculate，读取复算副本中的关键结果。如需修正公式，在原输出文件中更新并重新检查，完成后调用 submit。' };
        }
        if (!recalculateUsed) queued = { tool: 'recalculate', reason: 'draft_needs_review' };
      }

      if (draft && canSubmit() && !submitUsed) {
        const stalled = reviewTurns() >= loopReviewTurns && quiet >= 3 &&
          (repeatedCalls || quiet >= draftStallTurns);
        const reason = wouldStop ? 'stopped_after_review' : nearlyDone ? 'approaching_budget_limit' :
          stalled ? 'stalled_after_review' : null;
        if (reason) queued = { tool: 'submit', reason };
      }

      if (note && !firstNoticeTurn) firstNoticeTurn = number;
      return { note, continue: Boolean(queued || (draft && wouldStop && recalculations.length && !canSubmit())) };
    },
    takeToolChoice() {
      const selection = queued;
      queued = undefined;
      if (!selection || !draftVersion()) return undefined;
      if (selection.tool === 'submit') submitUsed = true;
      else recalculateUsed = true;
      return selection;
    },
    canSubmit,
    reviewPending() { return recalculations.length === 0; },
    audit() {
      return { recalculated_turns: recalculations, changed_after_review: revisions, review_turns_before_end: reviewTurns(),
        required_review_turns: requiredReviewTurns, compact_review_turn: previewTurn };
    },
  };
}
