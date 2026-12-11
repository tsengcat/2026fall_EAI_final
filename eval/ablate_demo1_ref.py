"""demo1 的參考畫面檢查：只給事後畫面 vs 前面加上 0 秒參考畫面（桌子還立著）。

demo1 的第 1 張 keyframe 就是影片第 0 格，「參考畫面 + keyframe」和 kf3 一樣，所以改用這個實驗，
檢查「E4B 靠和第 1 張比較來發現變化」在 demo1 是否也成立。
用無框圖（原始影片），避免框的干擾。struct_v2、think off、temperature 1.0。
用法：
    uv run python eval/ablate_demo1_ref.py --model gemma4:e4b --runs 10
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

EVAL = Path(__file__).resolve().parent
BENCH = EVAL.parent / "benchmark"
sys.path.insert(0, str(EVAL))
sys.path.insert(0, str(BENCH))
import gemma_eval as ge  # noqa: E402
from run_benchmark import call_ollama, score  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
IMG = BENCH / "data" / "demo1_glass_table" / "images"
FRAMES = {  # 秒 → 無框圖
    0.0: IMG / "kf3_raw" / "01_t00.00.jpg",
    10.29: IMG / "kf3_raw" / "03_t10.29.jpg",
    11.97: IMG / "uniform8_raw" / "07_t11.97.jpg",
    13.99: IMG / "uniform8_raw" / "08_t13.99.jpg",
}
VARIANTS = {
    "after1": [10.29],
    "ref_after1": [0.0, 10.29],
    "after3": [10.29, 11.97, 13.99],
    "ref_after3": [0.0, 10.29, 11.97, 13.99],
}


def make_case(ts):
    return {
        "messages": [
            {"role": "system", "content": ge.SYS_MULTI},
            {"role": "user", "content": ge.user_multi(ts), "images": [str(FRAMES[t]) for t in ts]},
        ],
        "response_schema": ge.schema_multi(len(ts)),
        "scoring": "accepted_values",
        # 事後畫面看不到狗在桌上，所以只計「翻倒」「玻璃」兩項；逐張只看桌子狀態
        "ground_truth": {
            "fields": {"furniture_fallen": [True], "glass_broken": [True]},
            "per_image": [{"table_state": ge.per_image_gt(t)["table_state"]} for t in ts],
        },
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gemma4:e4b")
    ap.add_argument("--runs", type=int, default=10)
    args = ap.parse_args()
    out = EVAL / "results" / f"demo1_ref_ablation_{args.model.replace(':', '_')}.jsonl"
    import ollama
    ollama.chat(model=args.model, messages=[{"role": "user", "content": "hi"}], think=False,
                options={"num_ctx": 16384, "num_predict": 1})
    st = defaultdict(lambda: defaultdict(int))
    with out.open("a", encoding="utf-8") as f:
        for name, ts in VARIANTS.items():
            case = make_case(ts)
            for run in range(args.runs):
                r = call_ollama(args.model, case, False, 1.0, 16384)
                s = score(case, r["content"])
                f.write(json.dumps({"variant": name, "t": ts, "model": args.model, "run": run,
                                    "content": r["content"], "wall_s": r["wall_s"], "score": s},
                                   ensure_ascii=False) + "\n")
                d = st[name]
                d["runs"] += 1
                d["fallen"] += s["detail"].get("furniture_fallen", False)
                d["glass"] += s["detail"].get("glass_broken", False)
                d["img_ok"] += s.get("img_ok", 0)
                d["img_n"] += s.get("img_n", 0)
                print(f"{name} run{run} {s['detail']} img {s.get('img_ok')}/{s.get('img_n')}", flush=True)
    print(f"\n| 組（{args.model}） | 時間（秒） | 翻倒 | 玻璃碎 | 逐張桌子狀態 |")
    print("|---|---|---|---|---|")
    for name, d in st.items():
        print(f"| {name} | {'、'.join(map(str, VARIANTS[name]))} | {d['fallen']}/{d['runs']} | "
              f"{d['glass']}/{d['runs']} | {d['img_ok']}/{d['img_n']} |")
    print(f"\n-> {out.relative_to(EVAL.parent)}")


if __name__ == "__main__":
    main()
