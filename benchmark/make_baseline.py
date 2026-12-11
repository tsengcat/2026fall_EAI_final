"""把 run_benchmark.py 的輸出彙整成基準檔。

合併進既有的基準檔：同一個 case + think 模式會被這次的結果覆蓋，其他項目保留。

範例：
    uv run python benchmark/make_baseline.py --out baselines/gemma4_e2b__demo1_glass_table.json \
        --runs runs/gemma4_e2b__20261211-205520.jsonl runs/gemma4_e2b__20261211-205719.jsonl
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
BENCH = Path(__file__).resolve().parent


def mean(xs):
    xs = list(xs)
    return round(sum(xs) / len(xs), 3) if xs else None


def aggregate(rows):
    sc = [r["score"] for r in rows]
    fields = sorted({k for s in sc for k in s.get("detail", {})})
    entry = {
        "runs": len(rows),
        "mean_ratio": mean(s["ok"] / s["n"] for s in sc if s["n"]),
        "field_hit_rate": {k: mean(s["detail"].get(k, False) for s in sc) for k in fields},
        "forbidden_rate": mean(bool(s.get("forbidden")) for s in sc),
        "parse_fail_rate": mean(bool(s.get("parse_fail")) for s in sc),
        "latency_s": mean(r["wall_s"] for r in rows),
        "prompt_tokens": mean(r.get("prompt_tokens") or 0 for r in rows),
        "gen_tokens": mean(r.get("gen_tokens") or 0 for r in rows),
        "temperature": rows[0].get("temperature"),
    }
    if "perception" in sc[0]:
        entry["perception_mean"] = mean(s["perception"] for s in sc)
        entry["inference_mean"] = mean(s["inference"] for s in sc)
    img_n = sum(s.get("img_n", 0) for s in sc)
    if img_n:
        entry["per_image_acc"] = round(sum(s.get("img_ok", 0) for s in sc) / img_n, 3)
    return entry


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True, help="run_benchmark.py 的輸出（相對 benchmark/）")
    ap.add_argument("--out", required=True, help="基準檔（相對 benchmark/），不存在就新建")
    args = ap.parse_args()

    groups = defaultdict(list)
    models = set()
    for p in args.runs:
        for line in (BENCH / p).read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                groups[(r["case_id"], r["think"])].append(r)
                models.add(r["model"])

    out = BENCH / args.out
    data = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {"model": ", ".join(sorted(models)), "cases": {}}
    for (cid, think), rows in groups.items():
        entry = aggregate(rows)
        entry["source_runs"] = sorted({Path(p).name for p in args.runs})
        data["cases"].setdefault(cid, {})["think_on" if think else "think_off"] = entry
    data.setdefault("merged_runs", [])
    data["merged_runs"] = sorted(set(data["merged_runs"]) | {Path(p).name for p in args.runs})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"merged {len(groups)} case×think entries from {len(args.runs)} run file(s) -> {out.relative_to(BENCH.parent)}")


if __name__ == "__main__":
    main()
