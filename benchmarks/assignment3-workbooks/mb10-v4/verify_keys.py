"""Verify frozen MB10 inputs, disjoint batches and formula-free comparison data."""

import hashlib
import json
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.utils.cell import coordinate_to_tuple

HASHES = {
    "MB4-E05": "55167997a3b57aafd5def8af057c08581c2e2261fe88979c64da994072fce34d",
    "MB4-E06": "1d5976877d72d880f1a60527d45ac238b30683322eacfe77d0a747c2304ecc7c",
    "MB4-E08": "33ac13eae9d487a48e6219a16cad16ac1a57c25abd8703445ea61474b1a46658",
    "MB4-M02": "c36dbf18f84b9fd8d45d49ce11e6490c6f0eb5e8f02ac1afb61d9d3474708c06",
    "MB4-M05": "936fdc5db62afe45e254bb979bdbf60dcea50effba595331ab852c4c809a25d4",
    "MB4-M07": "bf94e34473be8d37e6f87d44d25b7752332f1a8253a9fa6b817678a89932367d",
    "MB4-H05": "37ce102f046879369cb5e5a149657b493e875735e1516b7edf80f96ab23dc15d",
    "MB4-H07": "4d54ee5effc87ad8cc487bc2ad0ef9f19945fb959ccaf3766e4e0a5fb56fd8a0",
    "MB4-H09": "e733f6a40fff66d97538aa4be0120627729533677e6dca15963eb7dbb6b3b4d5",
    "MB4-H10": "7d2a39289c3b1116a5d922193c646bbf6525afb4c7c0c12b5642b0d58d177d9d",
    "tasks": "29f3b1270a91d812a5cbbb0214feac28a2b0085c718c41380a7dafa743c4d69c",
    "A": "6bc2e81ccec7a32a60377863142246b7a52e3e4d76880b6f390577068c5ba4b6",
    "B": "876582bd87d5efdfd10c3ad07bc3b64fcb8889f39d951ffa8099d8e537aeb428",
    "checks": "f335c59273b38d1bd67a2cc09711d8f4b6aae31d40dd1af3d9bb306a18e4d50a",
}
BASE = Path(__file__).resolve().parent


def require(condition, why):
    if not condition:
        raise ValueError(why)


def manifest():
    def load(label, filename):
        raw = (BASE / filename).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == HASHES[label], filename + " 摘要不符")
        return [json.loads(line) for line in raw.decode("utf8").splitlines()]

    all_tasks = load("tasks", "tasks.jsonl")
    index = {t["id"]: t for t in all_tasks}
    require(
        len(index) == len(all_tasks) == 10
        and index.keys() == set(HASHES) - {"tasks", "A", "B", "checks"},
        "题号不匹配",
    )
    inventory = []
    for part in "AB":
        batch = load(part, f"tasks-{part}.jsonl")
        require(len(batch) == 5 and all(t == index.get(t["id"]) for t in batch), "题单内容不一致")
        inventory.extend(dict(id=t["id"], difficulty=t["difficulty"], batch=part) for t in batch)
    require({r["id"] for r in inventory} == index.keys(), "分批题号不匹配")
    return inventory


def rebuild():
    inventory = manifest()
    raw = (BASE / "checks.json").read_bytes().replace(b"\r\n", b"\n")
    require(hashlib.sha256(raw).hexdigest() == HASHES["checks"], "核对数据摘要不符")
    keys = json.loads(raw)
    require(keys.keys() == {r["id"] for r in inventory}, "评分题号不匹配")
    for i, spec in keys.items():
        book = BASE / "books" / (i + ".xlsx")
        require(hashlib.sha256(book.read_bytes()).hexdigest() == HASHES[i], i + " 工作簿摘要不符")
        wb = load_workbook(book, read_only=False)
        try:
            cases = spec["cases"]
            require(not cases[0]["update"] and cases[0]["expected"], i + " 缺原始场景")
            seen = set()
            for case in cases:
                edits = case["update"]
                signature = json.dumps(edits, sort_keys=True)
                require(signature not in seen, i + " 场景重复")
                seen.add(signature)
                for addr, value in edits.items():
                    sheet, cell = addr.split("!")
                    r, c = coordinate_to_tuple(cell)
                    require(
                        5 <= r <= wb[sheet].max_row and 2 <= c <= wb[sheet].max_column,
                        i + " 变更越界",
                    )
                    require(
                        type(value) in (str, int, float)
                        and not str(value).lstrip().startswith("="),
                        i + " 变更值错误",
                    )
                require(len(case["expected"]) == len(cases[0]["expected"]), i + " 行数错误")
                for row in case["expected"]:
                    require(
                        len(row) == len(spec["headers"])
                        and all(type(n) in (int, float) for n in row[1:]),
                        i + " 核对值错误",
                    )
                    require(
                        type(row[0]) in (int, float, str)
                        and not str(row[0]).lstrip().startswith("="),
                        i + " 标识错误",
                    )
        finally:
            wb.close()
    return keys


if __name__ == "__main__":
    keys = rebuild()
    cases = [c for key in keys.values() for c in key["cases"]]
    checks = sum(len(row) for c in cases for row in c["expected"])
    require((len(keys), len(cases), checks) == (10, 142, 18254), "场景覆盖量不匹配")
    print(len(keys), "tasks", len(cases), "cases", checks, "checks")
