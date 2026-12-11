"""調查 E4B 為什麼在 demo3 的 kf7（7 張 keyframe）認不出狗拉窗簾，但 uniform5 可以。

每組換掉或增減幾張圖，其他條件不變（struct_v2、think off、temperature 1.0、每組 10 次）。
用法：
    uv run python eval/ablate_demo3.py --model gemma4:e4b --runs 10
結果：eval/results/demo3_ablation_<model>.jsonl
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

EVAL = Path(__file__).resolve().parent
sys.path.insert(0, str(EVAL))
sys.path.insert(0, str(EVAL.parent / "benchmark"))
import export_demo3 as d3  # noqa: E402
import gemma_eval as ge  # noqa: E402
from run_benchmark import call_ollama, score  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
FRAMES = EVAL / "inputs" / "demo3_ablation"

# tracked 影格（25 fps）。拉扯中：45 50 71 88 100 106 131 150 156；事件後：200 225 250 262 275 300 350
VARIANTS = {
    # 1. 是不是 3.52 s 那張特別清楚？uniform5 的第 2 張換成 kf7 裡其他拉扯中的畫面
    "A_u5_ref_88": [0, 88, 175, 262, 350],
    "A_u5_swap_45": [0, 45, 175, 262, 350],
    "A_u5_swap_71": [0, 71, 175, 262, 350],
    "A_u5_swap_106": [0, 106, 175, 262, 350],
    "A_u5_swap_131": [0, 131, 175, 262, 350],
    "A_u5_swap_156": [0, 156, 175, 262, 350],
    # 2. 被拉開的畫面越多越認不出來？總數固定 5 張，頭尾固定（0 s 綠畫面、14 s 恢復正常）
    "B_pulled1": [0, 88, 250, 300, 350],
    "B_pulled2": [0, 71, 131, 300, 350],
    "B_pulled3": [0, 71, 106, 156, 350],
    # 3. 只有 1 張拉扯畫面，總張數 1 / 2 / 3 / 8
    "C_n1_only88": [88],
    "C_n2": [88, 350],
    "C_n3": [0, 88, 350],
    "C_n8": [0, 88, 200, 225, 250, 275, 300, 350],
    # 4. 改 kf7 本身
    "D_kf7_ref": [5, 45, 71, 106, 131, 156, 181],
    "D_kf7_pulled_only": [45, 71, 106, 131, 156],
    "D_kf7_plus_after": [5, 45, 71, 106, 131, 156, 181, 350],
    "D_kf7_half_after": [5, 45, 106, 156, 262, 350],
    "D_kf7_2pulled_after": [5, 71, 131, 262, 350],
    # 5. 第二輪：拆開 kf7 頭尾兩張（0.2 s、7.24 s）的影響，以及開頭放「窗簾正常」對照畫面的效果
    "E_kf7_no_first": [45, 71, 106, 131, 156, 181],
    "E_kf7_no_last": [5, 45, 71, 106, 131, 156],
    "E_kf7_first_green": [0, 45, 71, 106, 131, 156, 181],
    "E_pulled_only_plus_green": [0, 45, 71, 106, 131, 156],
    "E_first02_88_14": [5, 88, 350],
    "E_first05_88_14": [12, 88, 350],
    "E_green_88": [0, 88],
    "E_first02_88": [5, 88],
    "E_green_88_724": [0, 88, 181],
    "E_88_724": [88, 181],
    "E_kf7_first05": [12, 45, 71, 106, 131, 156, 181],
    # 「偵測到狗之前的最後一格」（0.16 s）當參考畫面行不行？
    "F_kf7_first_n4": [4, 45, 71, 106, 131, 156, 181],
    "F_n4_plus_kf7": [4, 5, 45, 71, 106, 131, 156, 181],
}


def frame(n):
    p = FRAMES / f"n{n:03d}.jpg"
    if not p.exists():
        FRAMES.mkdir(parents=True, exist_ok=True)
        ge.ffmpeg_frame(d3.VIDEO, n, p, scale=d3.SIZE)
    return str(p)


def make_case(name, frames):
    ts = [round(n / d3.FPS, 2) for n in frames]
    return {
        "id": f"ablation/{name}",
        "messages": [
            {"role": "system", "content": d3.SYS_MULTI},
            {"role": "user", "content": ge.user_multi(ts), "images": [frame(n) for n in frames]},
        ],
        "response_schema": d3.schema_multi(len(frames)),
        "scoring": "accepted_values",
        "ground_truth": d3.multi_gt(ts),
    }, ts


PULLING = {45, 50, 71, 88, 100, 106, 131, 150, 156}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gemma4:e4b")
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()
    out = EVAL / "results" / f"demo3_ablation_{args.model.replace(':', '_')}.jsonl"
    import ollama
    ollama.chat(model=args.model, messages=[{"role": "user", "content": "hi"}], think=False,
                options={"num_ctx": 16384, "num_predict": 1})
    stats = defaultdict(lambda: defaultdict(int))
    with out.open("a", encoding="utf-8") as f:
        for name, frames in VARIANTS.items():
            if args.only and name not in args.only:
                continue
            case, ts = make_case(name, frames)
            for run in range(args.runs):
                r = call_ollama(args.model, case, False, 1.0, 16384)
                s = score(case, r["content"])
                try:
                    p = json.loads(r["content"])
                except json.JSONDecodeError:
                    p = {}
                per = p.get("per_image") or []
                pulled_seen = sum(1 for i, n in enumerate(frames) if n in PULLING and i < len(per)
                                  and per[i].get("curtain_state") == "pulled")
                row = {"variant": name, "frames": frames, "t": ts, "model": args.model, "run": run,
                       "content": r["content"], "wall_s": r["wall_s"], "score": s,
                       "pulled_frames": sum(n in PULLING for n in frames), "pulled_seen": pulled_seen}
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                st = stats[name]
                st["runs"] += 1
                st["pulled"] += p.get("dog_pulled_curtain") is True
                st["warning"] += p.get("alert_level") == "warning"
                st["img_pulled_seen"] += pulled_seen
                st["img_pulled_total"] += row["pulled_frames"]
                print(f"{name} run{run} pulled={p.get('dog_pulled_curtain')} alert={p.get('alert_level')} "
                      f"seen={pulled_seen}/{row['pulled_frames']} {r['wall_s']}s", flush=True)
    print("\n| 組 | 影格 | 拉窗簾 | warning | 拉扯畫面被標 pulled |")
    print("|---|---|---|---|---|")
    for name, st in stats.items():
        tot = st["img_pulled_total"]
        print(f"| {name} | {' '.join(f'{n / d3.FPS:.1f}' for n in VARIANTS[name])} | {st['pulled']}/{st['runs']} | "
              f"{st['warning']}/{st['runs']} | {st['img_pulled_seen']}/{tot} |")
    print(f"\n-> {out.relative_to(EVAL.parent)}")


if __name__ == "__main__":
    main()
