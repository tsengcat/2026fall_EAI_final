"""把 run_benchmark.py 的輸出彙整成基準檔。

合併進既有的基準檔：同一個 case + think 模式會被這次的結果覆蓋，其他項目保留。

加 --rescore 會用目前的 case 重新計分（不呼叫模型），例如 case 加了 derivation 之後補上「推導後」分數。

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
sys.path.insert(0, str(BENCH))
from run_benchmark import load_case_index, load_run_rows, score  # noqa: E402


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
    if any(s.get("derived") for s in sc):
        # 程式推導：解析失敗的那幾次算 0 分
        dv = [s.get("derived") or {"ok": 0, "n": 1, "detail": {}} for s in sc]
        entry["derived_mean_ratio"] = mean(d["ok"] / d["n"] for d in dv)
        entry["derived_field_hit_rate"] = {k: mean(d["detail"].get(k, False) for d in dv) for k in fields}
    return entry


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True, help="run_benchmark.py 的輸出（相對 benchmark/）")
    ap.add_argument("--out", required=True, help="基準檔（相對 benchmark/），不存在就新建")
    ap.add_argument("--rescore", action="store_true", help="用目前的 case 重新計分（例如 case 新增了 derivation 之後）")
    args = ap.parse_args()

    cases = load_case_index() if args.rescore else None
    groups = defaultdict(list)
    models = set()
    for p in args.runs:
        for r in load_run_rows(BENCH / p):
            if cases is not None:
                if r["case_id"] not in cases:
                    continue
                r["score"] = score(cases[r["case_id"]], r["content"])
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
