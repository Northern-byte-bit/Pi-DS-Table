import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { randomUUID } from 'node:crypto';
import { pathToFileURL } from 'node:url';
import { byteSize, hash, Stop } from './budget.mjs';
import { solve } from './xlsx-agent.mjs';
import { dispatchWorkbook } from './workbook-dispatch.mjs';
import { deliveryFeedback } from './workbook-delivery-feedback.mjs';

const maxWorkbook = 8 * 1024 * 1024;
const emptyArgs = { type: 'object', properties: {}, required: [], additionalProperties: false };
const shellArgs = { type: 'object', properties: { command: { type: 'string', minLength: 1, maxLength: 32768 } },
  required: ['command'], additionalProperties: false };
const inspectCode = fs.readFileSync(new URL('./workbook-inspect.py',import.meta.url),'utf8');
const bookChoice = { type:'string', enum:['input','output','review'] };
const sheetName = { type:'string',maxLength:31 };
const inspectArgs = { type:'object',properties:{ book:bookChoice,sheet:sheetName,
  keywords:{type:'array',maxItems:5,items:{type:'string',minLength:1,maxLength:80}} },additionalProperties:false };
const rangeArgs = { type:'object',properties:{ book:bookChoice,sheet:sheetName,
  range:{type:'string',maxLength:25},cached:{type:'boolean'} },required:['range'],additionalProperties:false };
const result = (content, details = {}) => ({ content: [{ type: 'text', text: content }], details });
const recalculate = `set -e
test -s /work/output.xlsx || { echo '请先保存 /work/output.xlsx。'; exit 1; }
profile=$(mktemp -d /tmp/pids-lo.XXXXXX)
trap 'rm -rf -- "$profile"' EXIT
directory=$(mktemp -d /work/recalc.XXXXXX)
# Match /work permissions inside this private per-task sandbox so the host can clean it.
chmod 0777 "$directory"
soffice "-env:UserInstallation=file://$profile" --headless --norestore --convert-to xlsx --outdir "$directory" /work/output.xlsx
test -s "$directory/output.xlsx"
chmod 0644 "$directory/output.xlsx"
printf '复算副本：%s/output.xlsx\\n' "$directory"`;
const previewLabel = '复算变更格（工作表、坐标、结果）：';
const recalculateWithPreview = recalculate +
  '\npython -I -B -c "$1" review_preview "$directory/output.xlsx" || true';

function takeWorkbook(work, relative='output.xlsx') {
  // Snapshot exactly the bytes present at submission. Input and evidence are outside /work.
  const file = path.join(work, relative);
  const flags = fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW | fs.constants.O_NONBLOCK;
  let fd;
  try {
    fd = fs.openSync(file, flags);
  } catch {
    throw Error('无法读取工作区普通工作簿：' + relative);
  }
  try {
    const stat = fs.fstatSync(fd);
    if (!stat.isFile() || stat.size < 4 || stat.size > maxWorkbook) {
      throw Error('output.xlsx 必须是 8 MiB 内的普通 XLSX 文件。');
    }
    const bytes = Buffer.alloc(stat.size + 1);
    let read = 0;
    while (read < bytes.length) {
      const count = fs.readSync(fd, bytes, read, bytes.length - read, read);
      if (!count) break;
      read += count;
    }
    const now = fs.fstatSync(fd);
    if (read !== stat.size || now.size !== stat.size || now.mtimeMs !== stat.mtimeMs ||
        !bytes.subarray(0, 4).equals(Buffer.from([80, 75, 3, 4]))) {
      throw Error('output.xlsx 内容不完整，请完成保存后再次提交。');
    }
    return bytes.subarray(0, read).toString('base64');
  } finally {
    fs.closeSync(fd);
  }
}

function watchDraft(work) {
  const file = path.join(work, 'output.xlsx');
  let lastKey, version, original;
  return () => {
    const stat = fs.lstatSync(file, { bigint: true, throwIfNoEntry: false });
    if (!stat?.isFile() || stat.size < 4 || stat.size > maxWorkbook) return null;
    const key = [stat.ino, stat.size, stat.mtimeNs, stat.ctimeNs].join(':');
    if (key === lastKey) return version;
    try {
      original ??= fs.readFileSync(path.join(work, '..', 'input', 'input.xlsx')).toString('base64');
      const candidate = takeWorkbook(work);
      lastKey = key;
      version = candidate === original ? null : key;
      return version;
    } catch {
      return null;
    }
  };
}

function clip(value) {
  const bytes = Buffer.from(value, 'utf8');
  if (bytes.length <= 8192) return value;
  return bytes.subarray(0, 4096).toString('utf8') + '\n[输出过长，中间部分省略]\n' +
    bytes.subarray(-4096).toString('utf8');
}

function runSandbox(command,time,runtime,input) {
  const ms = time();
  const limit = Math.max(0.01, (ms - 150) / 1000).toFixed(3);
  const receipt = 'pids-exit-' + randomUUID();
  const wrapper = 'receipt=$1; shift; "$@"; status=$?; printf "\\n%s:%s\\n" "$receipt" "$status" >&2; exit "$status"';
  const run = spawnSync('docker', ['exec', ...(input === undefined ? [] : ['-i']), '--workdir', '/work', runtime.name,
    'sh', '-c', wrapper, 'pids-tool', receipt, 'timeout', '--kill-after=1', limit, ...command],
    { input, encoding: 'utf8', timeout: ms, maxBuffer: 128 * 1024 });
  if (run.error && !['ETIMEDOUT', 'ENOBUFS'].includes(run.error.code)) {
    throw new Stop('environment_error', 'Docker 工具启动失败');
  }
  if (run.error) throw Error(run.error.code === 'ETIMEDOUT' ? '本次工具调用超时。' : '读取范围过大，请分段。');
  const completion = run.stderr?.match(new RegExp('\\n'+receipt+':([0-9]+)\\r?\\n$'));
  if (!completion || Number(completion[1]) !== run.status) {
    throw new Stop('environment_error', 'Docker 未返回容器内命令退出状态');
  }
  const show = clip([run.stdout, run.stderr.slice(0, completion.index)].filter(Boolean).join('\n'));
  if (run.status !== 0) throw Error(show + '\n[exit code ' + run.status + ']');
  return result(show || '[运行完成]');
}

export function session(task, sys, {time, runtime, recover = false, remainingSlots, publicSpec, preserveSourceSheets} = {}) {
  const {workbookFiles,writeRanges,deliveryName}=task.resources;
  const files = workbookFiles.map(file => '/input/' + file).join('、');
  const prompt = task.prompt + '\n只读资料：' + files + '。' +
    (writeRanges ? '\n允许修改的工作表及范围：' + JSON.stringify(writeRanges) + '。' : '') +
    (preserveSourceSheets ? '\n交付工作簿须保留所有原始工作表。' : '') +
    '可先用 inspect_workbook 定位表或标签，再用 read_range 读取相关范围。按题面要求保留源数据，以可重算公式连接需要联动的结果。将编辑稿保存为 /work/output.xlsx。用 recalculate 复算副本，再用 read_range 的 book=review 核对结果。最后对编辑稿调用 submit。当前目录为 /work。';
  const deliveryPrompt = deliveryName ? prompt + '\n提交后系统将工作簿封存为 ' + deliveryName + '。' : prompt;
  let submitted, review;
  const feedback = recover ? deliveryFeedback(watchDraft(runtime.work)) : undefined;
  const bash = cmd => runSandbox(['bash','--noprofile','--norc','-s'],time,runtime,cmd);
  const required = publicSpec && [...Object.values(publicSpec.required_cells),
    ...Object.values(publicSpec.required_ranges)].some(refs=>refs.length);
  function currentReview(draft) {
    if (review?.draft !== draft) return false;
    try {
      return review.replica === hash(takeWorkbook(runtime.work,review.path.slice('/work/'.length)));
    } catch {
      return false;
    }
  }
  const inspect = (op,args) => {
    if (args.book === 'review') {
      if (!currentReview(takeWorkbook(runtime.work)))
        throw Error('未找到与当前稿一致的复算副本，请重新调用 recalculate。');
      args = {...args,review_path:review.path};
    }
    return runSandbox(['python','-I','-B','-c',inspectCode,op,JSON.stringify(args)],time,runtime);
  };
  function recalculateDraft(draft,compact=false) {
    const recalculated = compact
      ? runSandbox(['bash','--noprofile','--norc','-c',recalculateWithPreview,'preview',inspectCode],time,runtime)
      : bash(recalculate);
    const text = recalculated.content[0].text;
    const reviewedPath = text.match(/^复算副本：(\/work\/recalc\.[A-Za-z0-9]+\/output\.xlsx)$/m)?.[1];
    if (!reviewedPath || draft !== takeWorkbook(runtime.work))
      throw Error('复算期间编辑稿已改动或复算副本未产出，请重新复算。');
    review = {path:reviewedPath,draft,replica:hash(takeWorkbook(runtime.work,reviewedPath.slice('/work/'.length)))};
    if (required) {
      try {
        const health = inspect('review_errors',{book:'review',public_spec:publicSpec}).content[0].text;
        review.error = health.split('\n').find(line=>line.startsWith('公开必填单元格有公式错误：'));
      } catch (error) {
        review = undefined;
        throw error;
      }
      if (review.error) recalculated.content[0].text += '\n' + review.error;
    }
    return recalculated;
  }
  const tools = [
    { name:'inspect_workbook',label:'定位工作簿资料',description:'列出工作表及边界，可搜索实际标签，最多16个坐标。input 是原件，output 是编辑稿，review 是复算副本。',parameters:inspectArgs,
      execute:async (_id,args)=>inspect('inspect_workbook',args) },
    { name:'read_range',label:'读取工作簿区域',description:'读取 A1 区域，单次最多160格。input 和 output 默认显示公式，review 默认显示刚复算的值。省略 sheet 时取首表。',parameters:rangeArgs,
      execute:async (_id,args)=>inspect('read_range',args) },
    { name: 'bash', label: '工作簿执行', description: '在无网络的 /work 执行 Bash。可用 Python、openpyxl 和 LibreOffice。建议按需查看工作表和范围。', parameters: shellArgs,
      execute: async (_id, { command }) => {
        if (typeof command !== 'string' || !command.trim() || command.length > 32768) throw Error('需要有效的 Bash 命令。');
        return bash(command);
      } },
    { name: 'recalculate', label: '复算工作簿副本', description: '用 LibreOffice 复算编辑稿的副本。用 book=review 读取结果，submit 交付编辑稿。无参数。',
      parameters: emptyArgs, execute: async () => {
        const draft = takeWorkbook(runtime.work);
        const firstReview = feedback?.reviewPending();
        const compact = firstReview && remainingSlots() === 2;
        const recalculated = recalculateDraft(draft,compact);
        if (!firstReview) return recalculated;
        if (compact && recalculated.content[0].text.split('\n').some(line => line.startsWith(previewLabel))) {
          return result(recalculated.content[0].text +
            '\n上面已列出更改范围内的复算结果。接下来一轮用于核对，如有必要请修正 /work/output.xlsx，然后调用 submit。',
            { review_preview: true });
        }
        return result(recalculated.content[0].text +
          '\n请用 book=review 核对关键结果及其公式所引用的数据。发现问题时修正 /work/output.xlsx，再按需复算和提交。');
      } },
    { name: 'submit', label: '提交工作簿', description: '锁定并交付 /work/output.xlsx。无参数。', parameters: emptyArgs,
      execute: async () => {
        if (feedback && !feedback.canSubmit()) {
          throw Error('本次运行要求先成功调用 recalculate，并留出检查或修正回合，再调用 submit。');
        }
        if (!submitted) {
          const draft = takeWorkbook(runtime.work);
          if (publicSpec?.sheets.length || preserveSourceSheets || writeRanges) {
            inspect('validate_delivery',{...publicSpec,preserve_source_sheets:preserveSourceSheets,write_ranges:writeRanges});
          }
          if (draft !== takeWorkbook(runtime.work)) throw Error('校验期间编辑稿已改动，请重新提交。');
          if (required && feedback && !currentReview(draft)) recalculateDraft(draft);
          if (currentReview(draft) && review.error) throw Error(review.error + '。请修正后重新复算。');
          submitted = { answer: draft };
        }
        return { ...result('工作簿已提交。'), terminate: true };
      } },
  ];
  return { sys, prompt:deliveryPrompt, tools, feedback, get result() { return submitted; }, get loaded() { return workbookFiles; } };
}

function simulationDraft(job) {
  const spec=job.public_delivery;
  if(spec?.sheets.length || job.preserve_source_sheets){
    const encoded=Buffer.from(JSON.stringify(spec)).toString('base64');
    return `python - <<'PIDS_SIMULATION'
from base64 import b64decode
from json import loads
from openpyxl import load_workbook

spec = loads(b64decode('${encoded}'))
workbook = load_workbook('/input/input.xlsx')
for kind in ('required_cells', 'required_ranges'):
    for name, refs in spec[kind].items():
        sheet = workbook[name] if name in workbook else workbook.create_sheet(name)
        for ref in refs:
            rows = sheet[ref] if ':' in ref else ((sheet[ref],),)
            for row in rows:
                for cell in row:
                    cell.value = 'SIMULATION'
for name in spec['sheets']:
    if name not in workbook:
        workbook.create_sheet(name)
if not spec['sheets']:
    workbook.create_sheet('PIDS simulation')['A1'] = 'SIMULATION'
workbook.save('/work/output.xlsx')
PIDS_SIMULATION`;
  }
  if(job.delivery_feedback)
    return `python -c "from openpyxl import Workbook; Workbook().save('/work/output.xlsx')"`;
  return 'cp /input/input.xlsx /work/output.xlsx';
}

function simulate(job) {
  let turn = 0;
  const save = simulationDraft(job);
  return async body => {
    const steps = [
      { name: 'inspect_workbook', arguments: '{}' },
      { name: 'read_range', arguments: '{"range":"A1:C2"}' },
      { name: 'bash', arguments: JSON.stringify({ command: save }) },
      { name: 'recalculate', arguments: '{}' },
      ...(job.delivery_feedback ? [
        { name: 'inspect_workbook', arguments: '{"book":"review"}' },
        { name: 'read_range', arguments: '{"book":"review","range":"A1"}' },
      ] : []),
      { name: 'submit', arguments: '{}' },
    ];
    const call = { id: 'sim_' + (turn + 1), type: 'function', function: steps[turn++] };
    const message = job.simulate_fail ? { content: '' } : { tool_calls: [call] };
    return { status: 200, payload: { model: body.model, usage: { prompt_tokens: 1, completion_tokens: 1, total_tokens: 2 },
      choices: [{ message, finish_reason: job.simulate_fail ? 'stop' : 'tool_calls' }] } };
  };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) try {
  const job = JSON.parse(fs.readFileSync(0, 'utf8'));
  if (job.check) {
    let largest = 0;
    for (const [i, entry] of job.checks.entries()) {
      const { sys, prompt, tools } = session(entry.task, entry.system,
        {preserveSourceSheets:job.preserve_source_sheets});
      const defs = tools.map(({ name, description, parameters }) => ({ type: 'function', function: { name, description, parameters } }));
      const bytes = byteSize({ messages: [{ role: 'system', content: sys }, { role: 'user', content: prompt }], tools: defs });
      if (bytes > entry.budget.context_bytes) throw Error('Input ' + (i + 1) + ': initial context too large');
      largest = Math.max(largest, bytes);
    }
    console.log(JSON.stringify({ checked: job.checks.length, largest_initial_bytes: largest }));
  } else {
    if (job.simulate) globalThis.fetch = async () => { throw Error('network disabled'); };
    const run = await solve(job, job.simulate ? simulate(job) : undefined,
      (task, mode, time, sys, fileMode, budget, remainingSlots) =>
        session(task, sys, {time,runtime:job.runtime,recover:job.delivery_feedback,remainingSlots,
          publicSpec:job.public_delivery,preserveSourceSheets:job.preserve_source_sheets}),
      (...args) => dispatchWorkbook(...args,job.token_left));
    if (job.simulate) {
      run.row.simulated_requests = run.row.http_requests;
      run.row.http_requests = run.row.input_tokens = run.row.output_tokens = 0;
    }
    process.stdout.write(JSON.stringify(run));
  }
} catch (error) {
  process.stderr.write(/^Input \d+:/.test(error.message) ? error.message : 'Workbook worker failed');
  process.exitCode = 1;
}
