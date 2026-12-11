"""比較三種事件欄位的來源（不呼叫模型，只重新計分已存的輸出）：
- 模型自填：模型自己填的事件欄位
- 推導：程式從逐張答案推出（case 的 derivation）
- 聯集：兩者任一說「有」就算有；警報取兩者較高的等級

範例：
    uv run python benchmark/compare_derived.py
    uv run python benchmark/compare_derived.py --runs runs/gemma4_e4b__*.jsonl --filter kf7

預設讀 runs/*.jsonl 和 ../eval/results/multi_gemma4_e2b.jsonl（demo1 E2B v2 的舊格式）。
只計有 derivation 的 case（多圖結構化）。
"""

import argparse
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
BENCH = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCH))
from run_benchmark import load_case_index, load_run_rows, score, score_fields  # noqa: E402
import json  # noqa: E402

DEFAULT_RUNS = ["runs/*.jsonl", "../eval/results/multi_gemma4_e2b.jsonl"]


def pct(x):
    return f"{x:.0%}"


def union_score(case, content, s):
    """聯集：布林欄位 OR；等級欄位取較高者（依 derivation 的 levels 順序）。"""
    if not s.get("derived"):
        return None
    p = json.loads(content)
    gt = case["ground_truth"]
    merged = dict(p)
    for k, rule in case["derivation"]["rules"].items():
        d = s["derived"]["values"][k]
        if rule["op"] == "level":
            rank = {v: len(rule["levels"]) - i for i, (v, _) in enumerate(rule["levels"])}
            rank[rule["default"]] = 0
            merged[k] = max((p.get(k), d), key=lambda v: rank.get(v, -1))
        else:
            merged[k] = bool(p.get(k)) or d
    fields = {k: v for k, v in gt["fields"].items() if v is not None}
    return score_fields(gt, fields, merged)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", default=DEFAULT_RUNS, help="run 檔（相對 benchmark/，可用 glob）")
    ap.add_argument("--filter", nargs="*", help="只看 case id 含這些字串的")
    args = ap.parse_args()

    cases = load_case_index()
    g = defaultdict(list)
    for pat in args.runs:
        for p in sorted(BENCH.glob(pat)):
            for r in load_run_rows(p):
                c = cases.get(r["case_id"])
                if not c or not c.get("derivation"):
                    continue
                if args.filter and not any(f in r["case_id"] for f in args.filter):
                    continue
                s = score(c, r["content"])
                s["union"] = union_score(c, r["content"], s)
                g[(c["dataset"], r["model"], r["think"], r["case_id"])].append(s)

    totals = defaultdict(lambda: [0, 0.0, 0.0, 0.0])
    neg_err = defaultdict(lambda: [0, 0, 0, 0])  # 正解為「否／normal」的欄位答錯次數：模型、推導、聯集、總數
    fields_by_ds = {}
    print("| 資料集 | 模型 | think | case | 次數 | 模型自填 | 推導後 | 聯集 | 推導救回 | 推導弄錯 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for (ds, model, think, cid), sc in sorted(g.items()):
        n = len(sc)
        m = sum(s["ok"] / s["n"] for s in sc) / n
        d = sum(s["derived"]["ok"] / s["derived"]["n"] for s in sc if s.get("derived")) / n
        u = sum(s["union"]["ok"] / s["union"]["n"] for s in sc if s.get("union")) / n
        gtf = cases[cid]["ground_truth"]["fields"]
        negs = [k for k in cases[cid]["derivation"]["rules"] if gtf.get(k) in ([False], ["normal"])]
        for s in sc:
            if not s.get("derived"):
                continue
            e = neg_err[(ds, model, think)]
            for k in negs:
                e[0] += not s["detail"][k]
                e[1] += not s["derived"]["detail"][k]
                e[2] += not s["union"]["detail"][k]
                e[3] += 1
        # 逐欄位：模型錯、推導對＝救回；模型對、推導錯＝弄錯
        fixed = broke = 0
        for s in sc:
            if not s.get("derived"):
                continue
            for k, ok in s["detail"].items():
                dk = s["derived"]["detail"][k]
                fixed += (not ok) and dk
                broke += ok and not dk
        derived_fields = list(cases[cid]["derivation"]["rules"])
        fields_by_ds[ds] = derived_fields
        print(f"| {ds} | {model} | {'on' if think else 'off'} | {cid.split('/', 2)[2]} | {n} | {pct(m)} | {pct(d)} | "
              f"{pct(u)} | {fixed} | {broke} |")
        t = totals[(ds, model, think)]
        t[0] += n
        t[1] += m * n
        t[2] += d * n
        t[3] += u * n

    print("\n| 資料集 | 模型 | think | 次數 | 模型自填 | 推導後 | 聯集 | 正解為「否」的欄位答錯（模型／推導／聯集） |")
    print("|---|---|---|---|---|---|---|---|")
    for key, (n, m, d, u) in sorted(totals.items()):
        ds, model, think = key
        e = neg_err[key]
        ne = f"{e[0]}／{e[1]}／{e[2]}（共 {e[3]}）" if e[3] else "沒有這類欄位"
        print(f"| {ds} | {model} | {'on' if think else 'off'} | {n} | {pct(m / n)} | {pct(d / n)} | {pct(u / n)} | {ne} |")
    for ds, f in fields_by_ds.items():
        print(f"\n{ds} 推導的欄位：{', '.join(f)}（其餘欄位沿用模型答案）")


if __name__ == "__main__":
    main()
