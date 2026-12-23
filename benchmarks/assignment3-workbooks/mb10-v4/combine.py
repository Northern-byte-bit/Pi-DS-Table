"""Aggregate graded A/B details. No plan rewriting or mixing unpaired records."""

from score import Path, argparse, js, read, require
from verify_keys import manifest


def combine(groups, inventory):
    require(len(groups) == 2, "需要两个不同批次")
    require(all(g.get("self_check") is False for g in groups), "自检不能作为正式成绩")
    engines = [g["engine"] for g in groups]
    require(len({e["plan_id"] for e in engines}) == 2, "重复计划")
    for field in ["protocol_id", "model", "image", "platform"]:
        require(
            engines[0][field] and engines[0][field] == engines[1][field], "两批设置不同 " + field
        )
    grades = {}
    for label, g in zip("AB", groups):
        expected = {t["id"] for t in inventory if t["batch"] == label}
        missed = {r["id"]: r["state"] for r in g["unsubmitted"]}
        require(
            len(missed) == len(g["unsubmitted"]) and not set(missed) & g["results"].keys(),
            "题号重复",
        )
        require(
            not set(missed.values()) & {"interrupted", "environment_error", "provider_error"},
            "基础设施故障",
        )
        require(
            expected == set(g["engine"]["task_hashes"]) == set(missed) | set(g["results"]),
            "批次不完整或不对应 " + label,
        )
        for i in expected:
            if i in missed:
                grades[i] = {"score": 0, "state": missed[i]}
            else:
                record = g["results"][i]
                require(
                    type(record["passed"]) is bool and record["artifact_sha256"], "交付信息不全"
                )
                grades[i] = {
                    "score": int(record["passed"]),
                    "state": "submitted",
                    "sha256": record["artifact_sha256"],
                }

    def stats(ids):
        n = sum(grades[i]["score"] for i in ids)
        return dict(passed=n, total=len(ids), accuracy=n / len(ids))

    tiers = {
        level: stats([t["id"] for t in inventory if t["difficulty"] == level])
        for level in ("easy", "medium", "hard")
    }
    require(len(grades) == 10 and [v["total"] for v in tiers.values()] == [3, 3, 4], "分档错误")
    return dict(
        model=engines[0]["model"],
        protocol_id=engines[0]["protocol_id"],
        plan_ids=[x["plan_id"] for x in engines],
        overall=stats(grades),
        by_tier=tiers,
        macro_accuracy=sum(v["accuracy"] for v in tiers.values()) / 3,
        items=grades,
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("A", type=Path)
    ap.add_argument("B", type=Path)
    args = ap.parse_args()
    print(js(combine([read(x / "details.json") for x in (args.A, args.B)], manifest())))
