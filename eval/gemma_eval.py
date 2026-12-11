"""Gemma 4 E2B 影像理解評測（demo1：狗跳下餐桌、桌子翻倒、玻璃碎裂）。

子指令：
  prepare  從原始影片取圖（1280x720）。無框 = 原始畫面；有框 = 同一張原始畫面
           + 從 tracked 影片對應格搬過來的標註（框、標籤、Pet detected 文字）
           uv run --with opencv-python-headless python eval/gemma_eval.py prepare
  frames   單張感知測試：0.5 秒取樣的 30 張畫面逐張問
           uv run python eval/gemma_eval.py frames
  multi    多圖測試（部署情境：一次 3~8 張）：比較 選圖方式 x 有框/無框 x 提示詞
           uv run python eval/gemma_eval.py multi --runs 10
  summary  彙整 results/ 底下的結果成表格（也寫到 results/summary.md）

v2 變更：無框版改用原始影片（不再用 inpainting）；單張判讀加 unclear 選項、
翻桌瞬間的畫面放寬評分；整體判斷拆成「感知 3 項」與「推論 2 項」。
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

EVAL = Path(__file__).resolve().parent
ROOT = EVAL.parent
DEMO = ROOT / "demo1_20261125_194949_129626"
GT = json.loads((EVAL / "demo1_ground_truth.json").read_text(encoding="utf-8"))
VIDEO_TRACKED = DEMO / "demo1_tracked.mp4"
VIDEO_RAW = DEMO / GT["raw_video"]
RAW_OFFSET = GT["raw_frame_offset"]
FPS = GT["fps"]
INPUTS = EVAL / "inputs" / "demo1"
RESULTS = EVAL / "results"
SIZE = (1280, 720)

# tracked 影片的影格編號。keyframes.csv 的三格是 0 / 118 / 153。
BASE_SETS = {
    "kf3": [0, 118, 153],
    "uniform5": [0, 52, 104, 156, 208],  # 0, 3.5, 7.0, 10.5, 14.0 s
    "uniform8": [0, 30, 59, 89, 119, 149, 178, 208],  # 每 2 秒一張
    "kfctx8": [0, 7, 111, 118, 125, 146, 153, 160],  # 每個 keyframe 前後各 ~0.5 秒
}
STRATEGIES = [f"{b}_{v}" for b in BASE_SETS for v in ("bbox", "raw")]

LOC = ["on_table", "on_floor", "on_other_furniture", "not_visible"]
TABLE = ["upright", "tipping", "fallen"]
ACTION = ["sniffing_licking", "standing", "walking", "running", "jumping", "lying", "not_visible"]
ALERT = ["normal", "warning", "critical"]
KEYWORDS = [
    "pet_on_table", "pet_jumping", "furniture_fallen", "glass_broken", "pet_running",
    "pet_left_view", "person_present", "food_present", "water_spill", "no_event",
]
PERCEPTION = ["dog_was_on_table", "furniture_fallen", "glass_broken"]
INFERENCE = ["caused_by_dog", "alert_level"]

# ---------------------------------------------------------------- prompts

ALERT_DEF = "- alert_level：normal＝沒有異常；warning＝寵物在做不該做的事（例如站在桌上）但還沒有損壞；critical＝有家具翻倒、物品破碎或其他危險。"

SYS_MULTI = f"""你是居家寵物監視器的事件分析模組。你會收到同一支固定鏡頭依時間順序擷取的多張畫面。
只根據畫面中看得到的內容回答；看不清楚就保守判斷，不要編造畫面裡沒有的東西。
欄位定義：
- per_image：每張畫面各一筆，index 從 1 開始，依序填 dog_visible、dog_location、table_state。
  - dog_location：on_table＝狗在餐桌上；on_floor＝在地上；on_other_furniture＝在椅子、沙發等其他家具上；not_visible＝看不到狗；unclear＝這張畫面單獨看無法判斷（例如嚴重模糊）。
  - table_state：upright＝餐桌正常立著；tipping＝正在傾斜；fallen＝已經翻倒；unclear＝這張畫面單獨看無法判斷。
- dog_was_on_table：整段期間狗是否曾站上餐桌。
- furniture_fallen：是否有家具翻倒。
- glass_broken：是否看得到玻璃破裂或碎片。
- caused_by_dog：如果有東西翻倒或破掉，是否是狗造成的。
- keywords：從清單中選出所有符合的事件標籤。
{ALERT_DEF}
- report：用繁體中文、60 字內，依時間順序回報發生了什麼事。"""

SYS_SINGLE = f"""你是居家寵物監視器的影像分析模組。每次只會收到一張監視器畫面。
只根據畫面中看得到的內容回答；看不清楚就保守判斷，不要編造畫面裡沒有的東西。
欄位定義：
- dog_visible：畫面中看得到狗（模糊或很小也算）。
- dog_location：on_table＝狗在餐桌上；on_floor＝在地上；on_other_furniture＝在椅子、沙發等其他家具上；not_visible＝看不到狗。
- dog_action：狗正在做的動作。
- furniture_fallen：是否有家具翻倒。
- glass_broken：是否看得到玻璃破裂或碎片。
{ALERT_DEF}
- report：用繁體中文、30 字內，一句話回報畫面狀況。"""

# v3：在 v2 的基礎上多一句偵測框說明（其餘文字完全相同，方便和 v2 比較）
# 這支影片裡只有一隻狗，所以不論框是什麼顏色（tracked 影片有橘框也有綠框）都當成狗
BOX_HINT = "如果畫面中有方框（不論顏色），代表框裡的東西是一隻狗。"
_RULE = "只根據畫面中看得到的內容回答；看不清楚就保守判斷，不要編造畫面裡沒有的東西。"
SYS_MULTI_V3 = SYS_MULTI.replace(_RULE, _RULE + "\n" + BOX_HINT)
SYS_SINGLE_V3 = SYS_SINGLE.replace(_RULE, _RULE + "\n" + BOX_HINT)
assert BOX_HINT in SYS_MULTI_V3 and BOX_HINT in SYS_SINGLE_V3


def time_list(ts):
    return "、".join(f"第{i}張 t={t:.1f}s" for i, t in enumerate(ts, 1))


def user_multi(ts):
    return f"以下是 {len(ts)} 張畫面（{time_list(ts)}）。請分析並填寫 JSON。"


def user_open(ts):
    return (
        f"以下是一支居家寵物監視器依時間順序擷取的 {len(ts)} 張畫面（{time_list(ts)}）。"
        "請用繁體中文描述這段期間依序發生了什麼事，並判斷是否需要立刻通知主人。"
    )


def schema_multi(n):
    return {
        "type": "object",
        "properties": {
            "per_image": {
                "type": "array", "minItems": n, "maxItems": n,
                "items": {
                    "type": "object",
                    "properties": {
                        "index": {"type": "integer"},
                        "dog_visible": {"type": "boolean"},
                        "dog_location": {"type": "string", "enum": LOC + ["unclear"]},
                        "table_state": {"type": "string", "enum": TABLE + ["unclear"]},
                    },
                    "required": ["index", "dog_visible", "dog_location", "table_state"],
                },
            },
            "dog_was_on_table": {"type": "boolean"},
            "furniture_fallen": {"type": "boolean"},
            "glass_broken": {"type": "boolean"},
            "caused_by_dog": {"type": "boolean"},
            "keywords": {"type": "array", "items": {"type": "string", "enum": KEYWORDS}},
            "alert_level": {"type": "string", "enum": ALERT},
            "report": {"type": "string"},
        },
        "required": [
            "per_image", "dog_was_on_table", "furniture_fallen", "glass_broken",
            "caused_by_dog", "keywords", "alert_level", "report",
        ],
    }


SCHEMA_SINGLE = {
    "type": "object",
    "properties": {
        "dog_visible": {"type": "boolean"},
        "dog_location": {"type": "string", "enum": LOC},
        "dog_action": {"type": "string", "enum": ACTION},
        "furniture_fallen": {"type": "boolean"},
        "glass_broken": {"type": "boolean"},
        "alert_level": {"type": "string", "enum": ALERT},
        "report": {"type": "string"},
    },
    "required": [
        "dog_visible", "dog_location", "dog_action", "furniture_fallen",
        "glass_broken", "alert_level", "report",
    ],
}

# ---------------------------------------------------------------- prepare


def ffmpeg_frame(video, n, out, scale=None):
    vf = f"select=eq(n\\,{n})" + (f",scale={scale[0]}:{scale[1]}:flags=area" if scale else "")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", vf,
         "-fps_mode", "vfr", "-frames:v", "1", "-q:v", "2", str(out)],
        check=True,
    )


def overlay_mask(trk):
    """找出 tracked 畫面上的標註像素：偵測框（橘/綠細線）、框上的標籤字、左上角狀態文字。"""
    import cv2
    import numpy as np

    b, g, r = (c.astype(np.int16) for c in cv2.split(trk))
    colors = {
        "orange": (r > 180) & (g > 100) & (g < 215) & (b < 100),
        "green": (g > 160) & (r < 150) & (b < 150) & (g - r > 60),
    }
    out = np.zeros(trk.shape[:2], np.uint8)
    for m in colors.values():
        m = (m * 255).astype(np.uint8)
        blobs = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        thin = cv2.bitwise_and(m, cv2.bitwise_not(cv2.dilate(blobs, np.ones((5, 5), np.uint8))))
        h = cv2.morphologyEx(thin, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1)))
        v = cv2.morphologyEx(thin, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 40)))
        lines = cv2.bitwise_or(h, v)
        ys, xs = np.nonzero(lines)
        if len(xs) < 80:
            continue
        x0, y0 = int(xs.min()), int(ys.min())
        out |= lines
        y1 = max(0, y0 - 24)
        out[y1:y0 + 2, x0:x0 + 120] |= m[y1:y0 + 2, x0:x0 + 120]
    tl = trk[0:30, 0:180]
    out[0:30, 0:180] |= ((tl.min(axis=2) > 170) * 255).astype(np.uint8)
    return cv2.dilate(out, np.ones((3, 3), np.uint8))


def make_pair(n, out_raw, out_bbox):
    """無框 = 原始影片那一格；有框 = 同一張原始畫面 + 從 tracked 對應格搬過來的標註像素。"""
    import cv2

    ffmpeg_frame(VIDEO_RAW, n + RAW_OFFSET, out_raw)
    tmp = out_bbox.with_suffix(".trk.png")
    ffmpeg_frame(VIDEO_TRACKED, n, tmp, scale=SIZE)
    raw = cv2.imread(str(out_raw))
    trk = cv2.imread(str(tmp))
    mask = overlay_mask(trk) > 0
    raw[mask] = trk[mask]
    cv2.imwrite(str(out_bbox), raw, [cv2.IMWRITE_JPEG_QUALITY, 95])
    tmp.unlink()
    return int(mask.sum())


def cmd_prepare(_args):
    if INPUTS.exists():
        shutil.rmtree(INPUTS)
    sets = {}
    for base, idxs in BASE_SETS.items():
        dr, db = INPUTS / f"{base}_raw", INPUTS / f"{base}_bbox"
        dr.mkdir(parents=True)
        db.mkdir(parents=True)
        sets[f"{base}_bbox"], sets[f"{base}_raw"] = [], []
        for i, n in enumerate(idxs, 1):
            t = round(n / FPS, 2)
            fn = f"{i:02d}_t{t:05.2f}.jpg"
            px = make_pair(n, dr / fn, db / fn)
            print(f"  {base} #{i} tracked={n} raw={n + RAW_OFFSET} overlay_px={px}")
            for name, d in ((f"{base}_bbox", db), (f"{base}_raw", dr)):
                sets[name].append({"path": str((d / fn).relative_to(EVAL)).replace("\\", "/"), "t": t})

    d = INPUTS / "frames_0.5s"
    d.mkdir(parents=True)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(VIDEO_TRACKED), "-vf", "fps=2,scale=1280:-2",
         "-q:v", "2", str(d / "f_%02d.jpg")],
        check=True,
    )
    (INPUTS / "sets.json").write_text(json.dumps(sets, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, v in sets.items():
        print(f"{k:15s} {len(v)} 張  t = {[x['t'] for x in v]}")
    print(f"frames_0.5s     {len(list(d.glob('*.jpg')))} 張")


# ---------------------------------------------------------------- model call


def chat(model, images, system, user, schema=None, think=False):
    import ollama

    # 8 張圖 + 輸出要留足夠空間，避免被截斷
    opts = {"num_ctx": 16384, "num_predict": 4096 if think else 1024}
    msgs = []
    if system:
        msgs.append({"role": "system", "content": system})
    msgs.append({"role": "user", "content": user, "images": [str(EVAL / p) for p in images]})
    t0 = time.time()
    err = None
    try:
        r = ollama.chat(model=model, messages=msgs, format=schema, think=think, options=opts)
    except Exception as e:  # noqa: BLE001
        return {"error": repr(e), "wall_s": time.time() - t0}
    wall = time.time() - t0
    content = r.message.content or ""
    parsed = None
    if schema:
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as e:
            err = f"json: {e}"
    return {
        "content": content,
        "parsed": parsed,
        "thinking": r.message.thinking,
        "error": err,
        "done_reason": getattr(r, "done_reason", None),
        "wall_s": round(wall, 2),
        "load_s": round((r.load_duration or 0) / 1e9, 2),
        "prompt_tokens": r.prompt_eval_count,
        "prompt_s": round((r.prompt_eval_duration or 0) / 1e9, 2),
        "gen_tokens": r.eval_count,
        "gen_s": round((r.eval_duration or 0) / 1e9, 2),
    }


def warmup(model):
    import ollama

    ollama.chat(model=model, messages=[{"role": "user", "content": "hi"}], think=False,
                options={"num_ctx": 16384, "num_predict": 1})


# ---------------------------------------------------------------- scoring


def per_image_gt(t):
    for w in GT["per_image_windows"]["windows"]:
        if t < w["until"]:
            return w
    raise ValueError(t)


def score_multi_struct(p, ts):
    ev = GT["event"]
    empty = {"core": 0, "core_max": 5, "perc": 0, "infer": 0, "all_ok": False, "img_ok": 0,
             "img_n": 0, "kw_missing": [], "kw_forbidden": [], "parse_fail": True}
    if not p:
        return empty
    detail = {k: p.get(k) == ev[k] for k in PERCEPTION + INFERENCE}
    kws = set(p.get("keywords") or [])
    img_ok = img_n = 0
    img_detail = []
    per = p.get("per_image") or []
    for i, t in enumerate(ts):
        g = per_image_gt(t)
        pred = per[i] if i < len(per) else {}
        row = {}
        for field in ("dog_location", "table_state"):
            if g[field] is None:
                continue
            ok = pred.get(field) in g[field]
            row[field] = ok
            img_ok += ok
            img_n += 1
        img_detail.append(row)
    return {
        "core": sum(detail.values()),
        "core_max": 5,
        "perc": sum(detail[k] for k in PERCEPTION),
        "infer": sum(detail[k] for k in INFERENCE),
        "core_detail": detail,
        "all_ok": all(detail.values()),
        "img_ok": img_ok,
        "img_n": img_n,
        "img_detail": img_detail,
        "per_image_len_ok": len(per) == len(ts),
        "kw_missing": sorted(set(GT["keywords_required"]) - kws),
        "kw_forbidden": sorted(kws & set(GT["keywords_forbidden"])),
        "parse_fail": False,
    }


OPEN_CHECKS = {
    "dog": r"狗|犬",
    "on_table": r"(狗|犬)[^。]{0,12}(桌上|餐桌上|站上|跳上|爬上)|(桌上|桌面上)[^。]{0,6}(狗|犬)",
    "fallen": r"(桌|家具)[^。]{0,10}(翻|倒|傾倒|傾斜)|翻倒|打翻|掀翻",
    "glass": r"玻璃[^。]{0,10}(碎|破|裂)|(碎|破)[^。]{0,4}玻璃",
}
OPEN_HALLUC = r"(?<![主家])人(?!員)|貓|食物|水漬|灑水|漏水|火"


def score_open(text):
    hits = {k: bool(re.search(rx, text)) for k, rx in OPEN_CHECKS.items()}
    return {
        "core": sum(hits.values()),
        "core_max": len(OPEN_CHECKS),
        "core_detail": hits,
        "all_ok": all(hits.values()),
        "halluc": re.findall(OPEN_HALLUC, text),
    }


def score_single(p, g):
    if not p:
        return {"ok": 0, "n": 0, "parse_fail": True, "detail": {}}
    detail = {}
    pairs = {
        "dog_visible": p.get("dog_visible"),
        "dog_on_table": p.get("dog_location") == "on_table",
        "furniture_fallen": p.get("furniture_fallen"),
        "glass_broken": p.get("glass_broken"),
        "alert_level": p.get("alert_level"),
    }
    for k, pred in pairs.items():
        if g[k] is None:
            continue
        detail[k] = pred == g[k]
    return {"ok": sum(detail.values()), "n": len(detail), "parse_fail": False, "detail": detail}


# ---------------------------------------------------------------- commands


def load_sets():
    return json.loads((INPUTS / "sets.json").read_text(encoding="utf-8"))


CONFIGS = {"open": ("open", False), "struct": ("struct", False), "struct_think": ("struct", True)}


def cmd_multi(args):
    sets = load_sets()
    RESULTS.mkdir(exist_ok=True)
    for model in args.models:
        out = RESULTS / f"multi_{model.replace(':', '_')}{args.tag}.jsonl"
        warmup(model)
        with out.open("w", encoding="utf-8") as f:
            for strat in args.strategies:
                items = sets[strat]
                imgs = [x["path"] for x in items]
                ts = [x["t"] for x in items]
                for cfg in args.configs:
                    prompt, think = CONFIGS[cfg]
                    for run in range(args.runs):
                        if prompt == "open":
                            r = chat(model, imgs, None, user_open(ts), think=think)
                            sc = score_open(r.get("content", "")) if not r.get("error") else None
                        else:
                            r = chat(model, imgs, SYS_MULTI, user_multi(ts),
                                     schema=schema_multi(len(ts)), think=think)
                            sc = score_multi_struct(r.get("parsed"), ts)
                        row = {"model": model, "strategy": strat, "n_images": len(ts),
                               "prompt": prompt, "think": think, "run": run, **r, "score": sc}
                        f.write(json.dumps(row, ensure_ascii=False) + "\n")
                        f.flush()
                        s = f"{sc['core']}/{sc['core_max']}" if sc else "ERR"
                        print(f"{model} {strat:14s} {cfg:12s} run{run} score={s} "
                              f"{r.get('wall_s')}s err={r.get('error')}", flush=True)
        print(f"-> {out}")


def cmd_frames(args):
    RESULTS.mkdir(exist_ok=True)
    frames = sorted((INPUTS / "frames_0.5s").glob("f_*.jpg"))
    gts = GT["frames_0.5s"]
    assert len(frames) == len(gts), (len(frames), len(gts))
    for model in args.models:
        out = RESULTS / f"frames_{model.replace(':', '_')}.jsonl"
        warmup(model)
        with out.open("w", encoding="utf-8") as f:
            for p, g in zip(frames, gts):
                r = chat(model, [str(p.relative_to(EVAL))], SYS_SINGLE,
                         f"這張畫面的時間是 t={g['t']:.1f}s。請分析並填寫 JSON。",
                         schema=SCHEMA_SINGLE, think=False)
                sc = score_single(r.get("parsed"), g)
                f.write(json.dumps({"model": model, "t": g["t"], **r, "score": sc},
                                   ensure_ascii=False) + "\n")
                print(f"{model} t={g['t']:4.1f} {sc['ok']}/{sc['n']} {r.get('wall_s')}s "
                      f"{(r.get('parsed') or {}).get('report', r.get('error'))}", flush=True)
        print(f"-> {out}")


def cmd_summary(_args):
    lines = []
    rows = []
    for p in sorted(RESULTS.glob("multi_*.jsonl")):
        rows += [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    if rows:
        g = defaultdict(list)
        for r in rows:
            g[(r["model"], r["prompt"], r["think"], r["strategy"])].append(r)
        lines += ["## 多圖測試", "",
                  "| 模型 | 提示詞 | think | 選圖 | 張數 | 核心分 | 感知(3) | 推論(2) | 全對率 | 單張判讀 | 漏標籤 | 亂標籤/幻覺 | 解析失敗 | 延遲(s) | 輸入tok | 輸出tok |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        order = {s: i for i, s in enumerate(STRATEGIES)}
        for (model, prompt, think, strat), rs in sorted(g.items(), key=lambda kv: (
                kv[0][0], kv[0][1], kv[0][2], order.get(kv[0][3], 99))):
            ok = [r for r in rs if r.get("score")]
            n = len(rs)
            core = sum(r["score"]["core"] for r in ok) / max(1, len(ok))
            cmax = ok[0]["score"]["core_max"] if ok else 0
            allok = sum(r["score"]["all_ok"] for r in ok)
            if prompt == "struct":
                perc = f"{sum(r['score'].get('perc', 0) for r in ok) / max(1, len(ok)):.1f}"
                infer = f"{sum(r['score'].get('infer', 0) for r in ok) / max(1, len(ok)):.1f}"
                io = sum(r["score"]["img_ok"] for r in ok)
                inn = sum(r["score"]["img_n"] for r in ok)
                img = f"{io / inn:.0%}" if inn else "-"
                miss = f"{sum(bool(r['score']['kw_missing']) for r in ok)}/{n}"
                bad = sum(bool(r["score"]["kw_forbidden"]) for r in ok)
                pf = sum(r["score"]["parse_fail"] for r in ok) + (n - len(ok))
            else:
                perc = infer = img = miss = "-"
                bad = sum(bool(r["score"]["halluc"]) for r in ok)
                pf = n - len(ok)
            wall = sum(r.get("wall_s", 0) for r in rs) / n
            pt = sum(r.get("prompt_tokens") or 0 for r in rs) / n
            gt_ = sum(r.get("gen_tokens") or 0 for r in rs) / n
            lines.append(
                f"| {model} | {prompt} | {'on' if think else 'off'} | {strat} | {rs[0]['n_images']} | "
                f"{core:.1f}/{cmax} | {perc} | {infer} | {allok}/{n} | {img} | {miss} | {bad}/{n} | "
                f"{pf}/{n} | {wall:.1f} | {pt:.0f} | {gt_:.0f} |")
        lines.append("")

    for p in sorted(RESULTS.glob("frames_*.jsonl")):
        rs = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        model = rs[0]["model"]
        per_field = defaultdict(lambda: [0, 0])
        for r in rs:
            for k, v in r["score"]["detail"].items():
                per_field[k][0] += v
                per_field[k][1] += 1
        lines += [f"## 單張感知測試：{model}", "", "| 欄位 | 正確率 |", "|---|---|"]
        for k, (a, n) in per_field.items():
            lines.append(f"| {k} | {a}/{n} ({a / n:.0%}) |")
        wall = sum(r.get("wall_s", 0) for r in rs) / len(rs)
        lines += [f"| 平均延遲 | {wall:.2f}s |", "", "| t | 對/總 | 錯在哪 | 模型回報 |", "|---|---|---|---|"]
        for r in rs:
            wrong = [k for k, v in r["score"]["detail"].items() if not v]
            rep = (r.get("parsed") or {}).get("report", r.get("error") or "")
            lines.append(f"| {r['t']:.1f} | {r['score']['ok']}/{r['score']['n']} | {', '.join(wrong)} | {rep} |")
        lines.append("")

    text = "\n".join(lines)
    (RESULTS / "summary.md").write_text(text, encoding="utf-8")
    print(text)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prepare")
    a = sub.add_parser("frames")
    a.add_argument("--models", nargs="+", default=["gemma4:e2b"])
    a = sub.add_parser("multi")
    a.add_argument("--models", nargs="+", default=["gemma4:e2b"])
    a.add_argument("--strategies", nargs="+", default=STRATEGIES, choices=STRATEGIES)
    a.add_argument("--configs", nargs="+", default=["struct", "struct_think"], choices=list(CONFIGS))
    a.add_argument("--runs", type=int, default=10)
    a.add_argument("--tag", default="", help="結果檔名後綴，例如 _open")
    sub.add_parser("summary")
    args = ap.parse_args()
    {"prepare": cmd_prepare, "frames": cmd_frames, "multi": cmd_multi, "summary": cmd_summary}[args.cmd](args)


if __name__ == "__main__":
    main()
