"""用 benchmark/cases/*.jsonl 對任一 Ollama 模型跑測試並自動計分。

範例：
    uv run python benchmark/run_benchmark.py --model gemma4:e2b --runs 3
    uv run python benchmark/run_benchmark.py --model gemma4:e2b --suite multi_image_event --filter kf3 --think
    uv run python benchmark/run_benchmark.py --model gemma4:e2b --cases cases/demo3_curtain_pull.jsonl \
        --baseline baselines/gemma4_e2b__demo3_curtain_pull.json

計分完全依 case 裡的 ground_truth，不需要改程式就能加入新影片的 case。
case 有 derivation 時，另外算「推導後」分數：事件欄位改由程式從逐張答案推出（score 的 derived）。
結果寫到 benchmark/runs/<model>__<時間>.jsonl。
"""

import argparse
import json
import re
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
BENCH = Path(__file__).resolve().parent


def load_cases(pattern, suite, filters):
    cases = []
    for p in sorted(BENCH.glob(pattern)):
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            c = json.loads(line)
            if suite and c["suite"] != suite:
                continue
            if filters and not any(f in c["id"] for f in filters):
                continue
            cases.append(c)
    return cases


def load_run_rows(path):
    """讀 runs/*.jsonl。也接受 eval/results/multi_gemma4_e2b*.jsonl（demo1 v2 的舊格式，用 strategy 對應 case id）。"""
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if "case_id" not in r and "strategy" in r:
            pname = {"struct": "struct_v2", "open": "open"}.get(r.get("prompt"))
            if not pname:
                continue
            r = {**r, "case_id": f"demo1_glass_table/multi/{r['strategy']}/{pname}"}
        rows.append(r)
    return rows


def load_case_index(pattern="cases/*.jsonl"):
    return {c["id"]: c for c in load_cases(pattern, None, None)}


def call_ollama(model, case, think, temperature, num_ctx):
    import ollama

    msgs = []
    for m in case["messages"]:
        m = dict(m)
        if "images" in m:
            m["images"] = [str(BENCH / p) for p in m["images"]]
        msgs.append(m)
    opts = {"num_ctx": num_ctx, "num_predict": 4096 if think else 1024}
    if temperature is not None:
        opts["temperature"] = temperature
    t0 = time.time()
    r = ollama.chat(model=model, messages=msgs, format=case.get("response_schema"), think=think, options=opts)
    return {
        "content": r.message.content or "",
        "thinking": r.message.thinking,
        "wall_s": round(time.time() - t0, 2),
        "prompt_tokens": r.prompt_eval_count,
        "gen_tokens": r.eval_count,
    }


def check(cond, per):
    """推導規則裡的條件：any / all / last 比對逐張欄位，and / or 組合。"""
    op = cond["op"]
    if op in ("and", "or"):
        vals = [check(c, per) for c in cond["of"]]
        return all(vals) if op == "and" else any(vals)
    match = lambda item: all(item.get(k) in v for k, v in cond["where"].items())
    if op == "any":
        return any(match(x) for x in per)
    if op == "all":
        return bool(per) and all(match(x) for x in per)
    if op == "last":
        return bool(per) and match(per[-1])
    raise ValueError(op)


def derive(rules, per):
    """依 case 的 derivation.rules，從逐張答案推出事件欄位。"""
    out = {}
    for field, rule in rules.items():
        if rule["op"] == "level":
            out[field] = next((v for v, c in rule["levels"] if check(c, per)), rule["default"])
        else:
            out[field] = check(rule, per)
    return out


def score_fields(gt, fields, p):
    detail = {k: p.get(k) in accepted for k, accepted in fields.items()}
    res = {"ok": sum(detail.values()), "n": len(detail), "detail": detail}
    for name, group in (gt.get("field_groups") or {}).items():
        res[name] = sum(detail.get(f, False) for f in group)
    return res


def score(case, content):
    gt = case["ground_truth"]
    if case["scoring"] == "regex":
        hits = {k: bool(re.search(rx, content)) for k, rx in gt["regex_checks"].items()}
        return {"ok": sum(hits.values()), "n": len(hits), "detail": hits,
                "forbidden": re.findall(gt["regex_forbidden"], content)}

    fields = {k: v for k, v in gt["fields"].items() if v is not None}
    try:
        p = json.loads(content)
    except json.JSONDecodeError:
        return {"ok": 0, "n": len(fields), "parse_fail": True}
    res = {**score_fields(gt, fields, p), "parse_fail": False}
    if case.get("derivation"):
        # 程式推導：能從逐張答案推出的事件欄位，用推導值取代模型自己填的值，其餘沿用模型的答案
        d = derive(case["derivation"]["rules"], p.get("per_image") or [])
        res["derived"] = {**score_fields(gt, fields, {**p, **d}), "values": d}
    if "per_image" in gt:
        per = p.get("per_image") or []
        ok = n = 0
        for i, g in enumerate(gt["per_image"]):
            pred = per[i] if i < len(per) else {}
            for f, accepted in g.items():
                if accepted is None:
                    continue
                n += 1
                ok += pred.get(f) in accepted
        res.update(img_ok=ok, img_n=n)
    if "keywords_required" in gt:
        kws = set(p.get("keywords") or [])
        res["kw_missing"] = sorted(set(gt["keywords_required"]) - kws)
        res["kw_forbidden"] = sorted(kws & set(gt["keywords_forbidden"]))
    res["forbidden"] = res.get("kw_forbidden", [])
    return res


def summarize(rows, baseline, think):
    g = defaultdict(list)
    for r in rows:
        g[r["case_id"]].append(r)
    key = "think_on" if think else "think_off"
    print(f"\n| case | runs | 得分率 | 推導後 | 基準 | 單張判讀 | 禁用標籤/幻覺 | 延遲(s) |")
    print("|---|---|---|---|---|---|---|---|")
    for cid, rs in g.items():
        sc = [r["score"] for r in rs]
        ratio = sum(s["ok"] / s["n"] for s in sc if s["n"]) / len(sc)
        io = sum(s.get("img_ok", 0) for s in sc)
        inn = sum(s.get("img_n", 0) for s in sc)
        bad = sum(bool(s.get("forbidden")) for s in sc)
        lat = sum(r["wall_s"] for r in rs) / len(rs)
        b = ((baseline or {}).get(cid) or {}).get(key, {}).get("mean_ratio")
        dv = [s["derived"]["ok"] / s["derived"]["n"] for s in sc if s.get("derived")]
        dr = f"{sum(dv) / len(sc):.0%}" if dv else "-"
        print(f"| {cid} | {len(rs)} | {ratio:.0%} | {dr} | {'-' if b is None else f'{b:.0%}'} | "
              f"{f'{io / inn:.0%}' if inn else '-'} | {bad}/{len(rs)} | {lat:.1f} |")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="Ollama 模型名稱，例如 gemma4:e2b")
    ap.add_argument("--cases", default="cases/*.jsonl", help="case 檔（相對 benchmark/ 的 glob）")
    ap.add_argument("--suite", choices=["multi_image_event", "single_frame"])
    ap.add_argument("--filter", nargs="*", help="只跑 id 含這些字串的 case")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--think", action="store_true")
    ap.add_argument("--temperature", type=float, default=None, help="不給就用 case 建議值")
    ap.add_argument("--num-ctx", type=int, default=16384)
    ap.add_argument("--baseline", nargs="+", help="基準檔（相對 benchmark/），可給多個，對照 mean_ratio")
    args = ap.parse_args()

    cases = load_cases(args.cases, args.suite, args.filter)
    if not cases:
        sys.exit("沒有符合條件的 case")
    baseline = {}
    for b in args.baseline or []:
        baseline.update(json.loads((BENCH / b).read_text(encoding="utf-8"))["cases"])
    out_dir = BENCH / "runs"
    out_dir.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out = out_dir / f"{args.model.replace(':', '_').replace('/', '_')}__{stamp}.jsonl"

    import ollama
    ollama.chat(model=args.model, messages=[{"role": "user", "content": "hi"}], think=False,
                options={"num_ctx": args.num_ctx, "num_predict": 1})  # 先載入模型，避免第一筆延遲失真

    rows = []
    with out.open("w", encoding="utf-8") as f:
        for c in cases:
            temp = args.temperature if args.temperature is not None else c.get("recommended_options", {}).get("temperature")
            for run in range(args.runs):
                r = call_ollama(args.model, c, args.think, temp, args.num_ctx)
                row = {"case_id": c["id"], "model": args.model, "think": args.think, "temperature": temp,
                       "run": run, **r, "score": score(c, r["content"])}
                rows.append(row)
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                print(f"{c['id']} run{run} {row['score']['ok']}/{row['score']['n']} {r['wall_s']}s", flush=True)
    summarize(rows, baseline, args.think)
    print(f"\n-> {out.relative_to(BENCH.parent)}")


if __name__ == "__main__":
    main()
