"""Score sealed MB10 v4 runs or test against team-provided reference workbooks."""

import argparse
import base64
import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
import zipfile
from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter as letter
from verify_keys import rebuild, require

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parents[2]))


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def js(o):
    return json.dumps(o, ensure_ascii=False, allow_nan=False)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def same(a, b):
    if isinstance(b, str):
        return type(a) == str and a == b
    return (
        type(a) in (float, int)
        and math.isfinite(a)
        and math.isclose(a, b, abs_tol=1e-5, rel_tol=1e-8)
    )


def cells(sheet):
    return {
        c.coordinate: (c.data_type, c.value) for c in sheet._cells.values() if c.value is not None
    }


def validate(data, src, key):
    require(0 < len(data) <= 8 * 1024**2, "文件大小异常")
    with zipfile.ZipFile(BytesIO(data)) as z:
        require(
            len(z.infolist()) <= 1024 and sum(x.file_size for x in z.infolist()) <= 64 * 1024**2,
            "解包大小异常",
        )
        for path in z.namelist():
            require(
                not re.search(
                    r"vbaproject|/externallinks/|/connections\.|/embeddings/", path, re.I
                ),
                "外部数据或宏",
            )
            if path.endswith((".rels", ".xml")):
                raw = z.read(path).lower()
                require(
                    not any(
                        x in raw
                        for x in (
                            b"<!doctype",
                            b"<!entity",
                            b"macroenabled",
                            b'targetmode="external"',
                        )
                    ),
                    "外部关系、宏或 XML 异常",
                )
    wb = load_workbook(BytesIO(data), keep_links=False)
    require(
        "Model" in wb.sheetnames and wb["Model"].sheet_state == "visible", "没有可见 Model 报表"
    )
    for n, expected in src.items():
        require(n in wb.sheetnames and cells(wb[n]) == expected, "原数据被改动 " + n)
    sh = wb["Model"]
    for j, h in enumerate(key["headers"], 2):
        require(sh.cell(4, j).value == h, "表头不匹配 " + letter(j) + "4")
    for row in sh.iter_rows(
        min_row=5,
        max_row=4 + len(key["cases"][0]["expected"]),
        min_col=2,
        max_col=len(key["headers"]) + 1,
    ):
        for c in row:
            if c.column > 2:
                require(
                    c.data_type == "f" and isinstance(c.value, str),
                    "业务结果必须为公式 " + c.coordinate,
                )
            if c.column == 2:
                require(c.value is not None, "缺标识 " + c.coordinate)
    for sheet in wb:
        for c in sheet._cells.values():
            if c.data_type == "f":
                require(
                    isinstance(c.value, str)
                    and not re.search(
                        r"\b(?:WEBSERVICE|DDE|RTD|HYPERLINK)\s*\(|\[(?:\d+|[^\]]+\.xls[xmb]?)\][^!,()]*!",
                        c.value,
                        re.I,
                    ),
                    "外部引用或不支持的公式",
                )
    return wb


def recalc(inp, out, image):
    names = sorted(p.name for p in inp.glob("*.xlsx"))
    if not names:
        return
    from workflow_harness import image_platform

    platform = image_platform(image)
    out.chmod(0o777)
    inp.chmod(0o755)
    for p in inp.iterdir():
        p.chmod(0o444)
    cmd = [
        "docker",
        "run",
        "--rm",
        "--label", "llm2026.project=llm2026",
        "--label", "llm2026.experiment=handover-final-replay",
        "--platform",
        platform,
        "--network",
        "none",
        "--read-only",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--user",
        "65534:65534",
        "--memory",
        "1g",
        "--cpus",
        "1",
        "--pids-limit",
        "96",
        "--tmpfs",
        "/tmp:rw,mode=1777,size=256m",
        "--env",
        "HOME=/tmp",
        "--mount",
        f"type=bind,src={inp},dst=/input,readonly",
        "--mount",
        f"type=bind,src={out},dst=/out",
        "--entrypoint",
        "soffice",
        image,
        "-env:UserInstallation=file:///tmp/lo",
        "--headless",
        "--norestore",
        "--convert-to",
        "xlsx",
        "--outdir",
        "/out",
        *["/input/" + f for f in names],
    ]
    r = subprocess.run(cmd, check=False, timeout=180, text=True, capture_output=True)
    if r.returncode or any(not (out / f).is_file() for f in names):
        raise RuntimeError(
            "复算未完整返回，停止评分并检查运行环境。" + r.stderr[-350:] + r.stdout[-300:]
        )


def grade(data, src, key, image):
    try:
        wb = validate(data, src, key)
    except (ValueError, KeyError, zipfile.BadZipFile) as e:
        return dict(passed=False, structure=False, issue=str(e), cases=[])
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        inp = Path(tmp) / "inputs"
        out = Path(tmp) / "recalculated"
        inp.mkdir()
        out.mkdir()
        for idx, case in enumerate(key["cases"]):
            restore = []
            for target, val in case["update"].items():
                name, addr = target.split("!")
                c = wb[name][addr]
                restore.append((c, c.value))
                c.value = val
            # openpyxl serialization drops stale formula caches on private, disposable test copies.
            wb.save(inp / f"test{idx:03d}.xlsx")
            for c, value in restore:
                c.value = value
        wb.close()
        recalc(inp, out, image)
        for idx, case in enumerate(key["cases"]):
            path = out / f"test{idx:03d}.xlsx"
            check = load_workbook(path, read_only=True, data_only=True, keep_links=False)
            issues = []
            count = 0
            grid = check["Model"].iter_rows(
                min_row=5,
                max_row=4 + len(case["expected"]),
                min_col=2,
                max_col=len(key["headers"]) + 1,
                values_only=True,
            )
            rows = list(grid)
            for r, expected in enumerate(case["expected"]):
                for j, value in enumerate(expected):
                    got = rows[r][j] if r < len(rows) and j < len(rows[r]) else None
                    count += 1
                    if not same(got, value):
                        issues.append(
                            dict(
                                cell=letter(j + 2) + str(r + 5),
                                metric=key["headers"][j],
                                expected=value,
                                got=str(got)[:100],
                            )
                        )
            check.close()
            results.append(
                dict(
                    case=case["name"],
                    passed=not issues,
                    checks=count,
                    errors=len(issues),
                    examples=issues[:5],
                )
            )
    return dict(
        passed=all(v["passed"] for v in results),
        structure=True,
        original=results[0]["passed"],
        passed_cases=sum(v["passed"] for v in results),
        cases=results,
    )


def controls(data, src, key, image):
    # Validator negative controls never enter official scoring.
    reference = load_workbook(BytesIO(data))

    def snapshot():
        b = BytesIO()
        reference.save(b)
        return b.getvalue()

    def must_reject():
        try:
            validate(snapshot(), src, key)
        except ValueError:
            return True
        raise RuntimeError("验收负对照意外通过")

    sh = reference["Model"]
    base = key["cases"][0]["expected"]
    first = sh["C5"]
    keep = first.value
    first.value = base[0][1]
    must_reject()
    first.value = None
    must_reject()
    first.value = keep
    source = reference[next(iter(src))]["B5"]
    old = source.value
    source.value = "changed"
    must_reject()
    source.value = old
    for r, line in enumerate(base, 5):
        for j, val in enumerate(line[1:], 3):
            sh.cell(r, j).value = "=" + format(val, ".15g")
    flat = grade(snapshot(), src, key, image)
    require(flat.get("original") and not flat["passed"], "固定值伪公式对照错误")
    reference.close()
    return {
        "static_number_rejected": True,
        "missing_cell_rejected": True,
        "source_edit_rejected": True,
        "frozen_formulas_pass_base": True,
        "frozen_formulas_rejected": True,
        "frozen_failures": sum(not c["passed"] for c in flat["cases"]),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    action = ap.add_mutually_exclusive_group(required=True)
    action.add_argument(
        "--self-check", type=Path, metavar="REFERENCE_DIR", help="组内参考解工作簿目录"
    )
    action.add_argument("--run", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    require(not args.out.exists(), "请使用新的结果目录")
    keys = rebuild()
    tasks = {
        t["id"]: t
        for t in map(json.loads, (BASE / "tasks.jsonl").read_text(encoding="utf8").splitlines())
    }
    public = {i: (BASE / t["resources"]["workbook"]["xlsx"]).read_bytes() for i, t in tasks.items()}
    todo = []
    scores = []
    results = {}
    engine = {}
    unsubmitted = []
    import workflow_harness as wf

    if args.self_check:
        image = wf.image_id()
        engine["platform"] = wf.image_platform(image)
        for i in tasks:
            todo.append((i, (args.self_check / (i + ".xlsx")).read_bytes(), None))
    else:
        import protocol as p
        import reporting

        root = args.run.resolve()
        meta = read(root / "run.json")
        plan = read(root / "plan.json")
        require(
            meta["simulation"] is False and meta["plan_id"] == plan["plan_id"],
            "模拟运行或计划不匹配",
        )
        wf.verify(plan, code=True)
        require(plan.get("grading_engine") == wf.GRADING_ENGINE, "复算协议不匹配")
        image = plan["workbook_image"]
        require(
            re.fullmatch("sha256:[0-9a-f]{64}", image)
            and wf.image_platform(image) == plan["workbook_platform"],
            "冻结镜像或平台不匹配",
        )
        rows = p.jsonl(root / "predictions.jsonl")
        require(len(plan["models"]) == 1, "每计划仅允许一个模型")
        entries = {e["id"]: e for e in plan["tasks"]}
        require(set(entries) <= set(keys), "计划含非本组题目")
        require(set(entries) == {row["id"] for row in rows}, "运行不完整，请先核实基础设施")
        reporting.summarize(plan, rows)
        for row in rows:
            i = row["id"]
            task = entries[i]
            require(
                row["simulation"] is False
                and row["task_hash"] == task["task_hash"]
                and row["plan_id"] == plan["plan_id"],
                "记录不对应",
            )
            require(
                set(task["assets"]) == {"input.xlsx"}
                and task["task"]["resources"] == {"workbookFiles": ["input.xlsx"]}
                and task["assets"]["input.xlsx"]["sha256"] == sha(public[i])
                and task["task"]["prompt"] == tasks[i]["prompt"]
                and task["task"]["id"] == i
                and base64.b64decode(task["assets"]["input.xlsx"]["data"], validate=True)
                == public[i]
                and task["difficulty"] == tasks[i]["difficulty"]
                and task["capability"] == tasks[i]["capability"]
                and task["deliverable"] == wf.normalize(tasks[i]["deliverable"]),
                "题目与评分器不匹配",
            )
            require(row["state"] not in wf.attempts.INFRA, "存在基础设施故障，不能计零")
            if row["state"] not in wf.attempts.DELIVERED:
                unsubmitted.append(dict(id=i, state=row["state"]))
                continue
            a = row["artifact"]
            f = (root / a["path"]).resolve()
            require(root in f.parents and f.is_file(), "答卷路径无效")
            data = f.read_bytes()
            require(a["sha256"] == sha(data), "封存摘要不符")
            todo.append((i, data, {k: row[k] for k in ["plan_id", "model", "id"]}))
        engine.update(
            protocol_id=plan["protocol_id"],
            plan_id=plan["plan_id"],
            model=plan["models"][0],
            platform=plan["workbook_platform"],
            task_hashes={i: t["task_hash"] for i, t in entries.items()},
        )
    if image:
        require(re.fullmatch("sha256:[0-9a-f]{64}", image), "需固定镜像摘要")
    engine["image"] = image
    for i, data, identity in todo:
        wb = load_workbook(BytesIO(public[i]))
        src = {sh.title: cells(sh) for sh in wb}
        wb.close()
        result = grade(data, src, keys[i], image)
        result["artifact_sha256"] = sha(data)
        if args.self_check:
            require(
                result["passed"],
                i
                + " "
                + js([c for c in result["cases"] if not c["passed"]][:2])
                + str(result.get("issue", "")),
            )
            result["controls"] = controls(data, src, keys[i], image)
        else:
            scores.append(dict(**identity, score=int(result["passed"])))
        results[i] = result
        print(
            i,
            result["passed"],
            result.get("passed_cases", 0),
            "/",
            len(keys[i]["cases"]),
            flush=True,
        )
    if not args.self_check:
        summary = reporting.summarize(plan, rows, scores)
        require(summary["complete"], "未完成，停止发分")
    args.out.mkdir(parents=True)
    (args.out / "details.json").write_text(
        js(
            dict(
                self_check=bool(args.self_check),
                engine=engine,
                unsubmitted=unsubmitted,
                results=results,
            )
        )
        + "\n",
        encoding="utf8",
    )
    if not args.self_check:
        (args.out / "graded-summary.json").write_text(js(summary) + "\n", encoding="utf8")
        (args.out / "scores.jsonl").write_text(
            "".join(js(s) + "\n" for s in scores), encoding="utf8"
        )


if __name__ == "__main__":
    main()
