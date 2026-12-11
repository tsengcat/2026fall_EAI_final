"""把 eval/ 這次的測試匯出成 benchmark/ 底下可重複使用的資料包。

內容：圖片（有框／無框）、prompt、JSON schema、可接受答案、E2B 基準結果。
用法（先跑過 gemma_eval.py prepare / multi / frames）：
    uv run python eval/export_benchmark.py
"""

import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path

EVAL = Path(__file__).resolve().parent
sys.path.insert(0, str(EVAL))
import gemma_eval as ge  # noqa: E402

ROOT = EVAL.parent
BENCH = ROOT / "benchmark"
DS = "demo1_glass_table"
DATA = BENCH / "data" / DS
CASES = BENCH / "cases" / f"{DS}.jsonl"
BASELINE = BENCH / "baselines" / f"gemma4_e2b__{DS}.json"

BOX = "偵測框 + 左上角 Pet detected 文字"
TXT = "只有左上角 No pet detected 文字（沒有框）"
# 有框版每張帶的標註（依 prepare 時從 tracked 影片搬過來的結果）
OVERLAY = {
    "kf3": [BOX, BOX, BOX],
    "uniform5": [BOX, BOX, TXT, TXT, TXT],
    "uniform8": [BOX] * 4 + [TXT] * 4,
    "kfctx8": [BOX, BOX, TXT, BOX, TXT, TXT, BOX, BOX],
}
SELECTION_DESC = {
    "kf3": "pipeline 的 3 張 keyframe（keyframes.csv）",
    "uniform5": "平均取樣 5 張",
    "uniform8": "每 2 秒取 1 張，共 8 張",
    "kfctx8": "3 張 keyframe 各補前後 ~0.5 秒，共 8 張",
}
# 單張組（tracked 影片原樣）每張的標註，依掃描結果
SINGLE_ORANGE = {0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.5, 4.0, 6.0, 10.5}
SINGLE_GREEN = {6.5, 7.0}


def single_overlay(t):
    if t in SINGLE_ORANGE:
        return "橘色偵測框 + Pet detected 文字"
    if t in SINGLE_GREEN:
        return "綠色偵測框 + Pet detected 文字"
    return "只有 No pet detected 文字（沒有框）"


MULTI_PROMPTS = [("struct_v2", ge.SYS_MULTI), ("struct_v3", ge.SYS_MULTI_V3)]
SINGLE_PROMPTS = [("single_v2", ge.SYS_SINGLE), ("single_v3", ge.SYS_SINGLE_V3)]
LOC_NOT_TABLE = ["on_floor", "on_other_furniture", "not_visible"]
OPTIONS = {"temperature": 1.0, "num_ctx": 16384}
SOURCE = {
    "raw_video": f"demo1_20261125_194949_129626/{ge.GT['raw_video']}",
    "tracked_video": "demo1_20261125_194949_129626/demo1_tracked.mp4",
    "raw_frame_offset": ge.RAW_OFFSET,
    "fps": ge.FPS,
}
ANNOTATION = "Claude 依 0.5 秒逐格檢視標註（2026-12-11），尚未經人工複核"


# 程式推導：能從逐張答案推出的事件欄位（glass_broken 推不出來，沿用模型的答案）
# tipping 也算翻倒：逐張正解在桌子倒下後本來就接受 tipping（靜態圖分不出正在倒還是已經倒）
_ON_TABLE = {"op": "any", "where": {"dog_location": ["on_table"]}}
_FALLEN = {"op": "any", "where": {"table_state": ["tipping", "fallen"]}}
DERIVATION = {
    "note": "任一張 on_table → 狗上過桌；任一張 tipping 或 fallen → 翻倒；翻倒且上過桌 → 狗造成的；"
            "警報：翻倒 critical、上過桌 warning、否則 normal。glass_broken 沿用模型答案",
    "rules": {
        "dog_was_on_table": _ON_TABLE,
        "furniture_fallen": _FALLEN,
        "caused_by_dog": {"op": "and", "of": [_FALLEN, _ON_TABLE]},
        "alert_level": {"op": "level", "levels": [["critical", _FALLEN], ["warning", _ON_TABLE]], "default": "normal"},
    },
}


def copy_img(src_rel, dst_rel):
    dst = DATA / dst_rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(EVAL / src_rel, dst)
    return str(dst.relative_to(BENCH)).replace("\\", "/")


def acc(v):
    return None if v is None else [v]


def multi_gt(ts):
    g = ge.GT
    return {
        "fields": {k: [v] for k, v in g["event"].items()},
        "field_groups": {"perception": ge.PERCEPTION, "inference": ge.INFERENCE},
        "per_image": [{k: w[k] for k in ("dog_location", "table_state")} for w in map(ge.per_image_gt, ts)],
        "keywords_required": g["keywords_required"],
        "keywords_allowed": g["keywords_allowed"],
        "keywords_forbidden": g["keywords_forbidden"],
        "annotation": ANNOTATION,
    }


def single_gt(f):
    loc = None if f["dog_on_table"] is None else (["on_table"] if f["dog_on_table"] else LOC_NOT_TABLE)
    return {
        "fields": {
            "dog_visible": acc(f["dog_visible"]),
            "dog_location": loc,
            "furniture_fallen": acc(f["furniture_fallen"]),
            "glass_broken": acc(f["glass_broken"]),
            "alert_level": acc(f["alert_level"]),
        },
        "scene_note": f["note"],
        "annotation": ANNOTATION,
    }


def build_cases():
    sets = ge.load_sets()
    cases = []
    for strat in ge.STRATEGIES:
        base, variant = strat.rsplit("_", 1)
        items = sets[strat]
        ts = [x["t"] for x in items]
        imgs = []
        for i, x in enumerate(items):
            n_trk = ge.BASE_SETS[base][i]
            imgs.append({
                "path": copy_img(x["path"], f"images/{strat}/{Path(x['path']).name}"),
                "t": x["t"],
                "raw_frame": n_trk + ge.RAW_OFFSET,
                "tracked_frame": n_trk,
                "overlay": OVERLAY[base][i] if variant == "bbox" else "無標註（原始畫面）",
            })
        paths = [im["path"] for im in imgs]
        common = {
            "suite": "multi_image_event",
            "dataset": DS,
            "selection": base,
            "selection_desc": SELECTION_DESC[base],
            "variant": variant,
            "n_images": len(imgs),
            "images": imgs,
            "source": SOURCE,
            "recommended_options": OPTIONS,
        }
        for pname, system in MULTI_PROMPTS:
            cases.append({
                "id": f"{DS}/multi/{strat}/{pname}",
                **common,
                "prompt": pname,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": ge.user_multi(ts), "images": paths},
                ],
                "response_schema": ge.schema_multi(len(imgs)),
                "scoring": "accepted_values",
                "ground_truth": multi_gt(ts),
                "derivation": DERIVATION,
            })
        if base == "kf3":
            cases.append({
                "id": f"{DS}/multi/{strat}/open",
                **common,
                "prompt": "open",
                "messages": [{"role": "user", "content": ge.user_open(ts), "images": paths}],
                "response_schema": None,
                "scoring": "regex",
                "ground_truth": {"regex_checks": ge.OPEN_CHECKS, "regex_forbidden": ge.OPEN_HALLUC,
                                 "annotation": ANNOTATION},
            })

    frames = sorted((ge.INPUTS / "frames_0.5s").glob("f_*.jpg"))
    for p, f in zip(frames, ge.GT["frames_0.5s"]):
        path = copy_img(p.relative_to(EVAL), f"images/single_frames_0.5s/{p.stem}_t{f['t']:04.1f}.jpg")
        for pname, system in SINGLE_PROMPTS:
            cases.append({
                "id": f"{DS}/single/t{f['t']:04.1f}/{pname}",
                "suite": "single_frame",
                "dataset": DS,
                "variant": "tracked",
                "n_images": 1,
                "images": [{"path": path, "t": f["t"], "overlay": single_overlay(f["t"])}],
                "source": SOURCE,
                "recommended_options": OPTIONS,
                "prompt": pname,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": f"這張畫面的時間是 t={f['t']:.1f}s。請分析並填寫 JSON。", "images": [path]},
                ],
                "response_schema": ge.SCHEMA_SINGLE,
                "scoring": "accepted_values",
                "ground_truth": single_gt(f),
            })
    return cases


def load_rows(p):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def mean(xs):
    xs = list(xs)
    return round(sum(xs) / len(xs), 3) if xs else None


def build_baseline():
    out = {}
    g = defaultdict(list)
    for r in load_rows(ge.RESULTS / "multi_gemma4_e2b.jsonl"):
        g[(f"{DS}/multi/{r['strategy']}/struct_v2", r["think"])].append(r)
    for r in load_rows(ge.RESULTS / "multi_gemma4_e2b_open.jsonl"):
        g[(f"{DS}/multi/{r['strategy']}/open", r["think"])].append(r)
    for (cid, think), rs in g.items():
        sc = [r["score"] for r in rs]
        entry = {
            "runs": len(rs),
            "mean_ratio": mean(s["core"] / s["core_max"] for s in sc),
            "field_hit_rate": {k: mean(s["core_detail"][k] for s in sc) for k in sc[0]["core_detail"]},
            "latency_s": mean(r["wall_s"] for r in rs),
            "prompt_tokens": mean(r.get("prompt_tokens") or 0 for r in rs),
            "gen_tokens": mean(r.get("gen_tokens") or 0 for r in rs),
        }
        if "perc" in sc[0]:
            entry.update(
                perception_mean=mean(s["perc"] for s in sc),
                inference_mean=mean(s["infer"] for s in sc),
                per_image_acc=round(sum(s["img_ok"] for s in sc) / max(1, sum(s["img_n"] for s in sc)), 3),
                forbidden_kw_rate=mean(bool(s["kw_forbidden"]) for s in sc),
                parse_fail_rate=mean(s["parse_fail"] for s in sc),
            )
        else:
            entry["hallucination_rate"] = mean(bool(s["halluc"]) for s in sc)
        out.setdefault(cid, {})["think_on" if think else "think_off"] = entry
    for r in load_rows(ge.RESULTS / "frames_gemma4_e2b.jsonl"):
        s = r["score"]
        out[f"{DS}/single/t{r['t']:04.1f}/single_v2"] = {"think_off": {
            "runs": 1, "mean_ratio": round(s["ok"] / s["n"], 3) if s["n"] else None,
            "field_ok": s["detail"], "latency_s": r["wall_s"],
            "prompt_tokens": r.get("prompt_tokens"), "report": (r.get("parsed") or {}).get("report"),
        }}
    return {
        "model": "gemma4:e2b",
        "quantization": "Q4_K_M",
        "runtime": "Ollama 0.40.16",
        "hardware": "NVIDIA GeForce RTX 5070 12GB",
        "date": "2026-12-11",
        "options": {**OPTIONS, "note": "multi：think 關/開各 10 次；open：think 關 10 次；single：think 關 1 次。v2 項目由 eval/results 產生，其他項目由 benchmark/make_baseline.py 從 runs/ 合併"},
        "mean_ratio_definition": "每次得分 = 命中欄位數 / 計分欄位數，再取平均（multi struct 為核心 5 項）",
        "cases": out,
    }


def main():
    for d in (DATA, BENCH / "cases", BENCH / "baselines"):
        if d == DATA and d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)
    cases = build_cases()
    CASES.write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in cases) + "\n", encoding="utf-8")

    prompts = DATA / "prompts"
    prompts.mkdir(exist_ok=True)
    (prompts / "system_multi_struct_v2.txt").write_text(ge.SYS_MULTI, encoding="utf-8")
    (prompts / "system_single_v2.txt").write_text(ge.SYS_SINGLE, encoding="utf-8")
    (prompts / "system_multi_struct_v3.txt").write_text(ge.SYS_MULTI_V3, encoding="utf-8")
    (prompts / "system_single_v3.txt").write_text(ge.SYS_SINGLE_V3, encoding="utf-8")
    (prompts / "user_templates.txt").write_text(
        "[multi struct_v2]\n" + ge.user_multi([0.0, 7.9, 10.3]) + "\n\n"
        "[multi open]\n" + ge.user_open([0.0, 7.9, 10.3]) + "\n\n"
        "[single v2]\n這張畫面的時間是 t=0.0s。請分析並填寫 JSON。\n", encoding="utf-8")
    (prompts / "schema_multi_n3.json").write_text(
        json.dumps(ge.schema_multi(3), ensure_ascii=False, indent=2), encoding="utf-8")
    (prompts / "schema_single.json").write_text(
        json.dumps(ge.SCHEMA_SINGLE, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.copy2(EVAL / "demo1_ground_truth.json", DATA / "ground_truth_source.json")

    # 合併：基準檔裡已有的項目優先（可能已由 make_baseline.py --rescore 補上推導後分數）；
    # eval/results 只用來補基準檔裡還沒有的 v2 項目
    new = build_baseline()
    if BASELINE.exists():
        old = json.loads(BASELINE.read_text(encoding="utf-8"))
        for cid, modes in old.get("cases", {}).items():
            for mode, entry in modes.items():
                new["cases"].setdefault(cid, {})[mode] = entry
        if old.get("merged_runs"):
            new["merged_runs"] = old["merged_runs"]
    BASELINE.write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
    by_suite = defaultdict(int)
    for c in cases:
        by_suite[c["suite"]] += 1
    n_img = len(list(DATA.rglob("*.jpg")))
    print(f"cases: {len(cases)} {dict(by_suite)} -> {CASES.relative_to(ROOT)}")
    print(f"images: {n_img} -> {DATA.relative_to(ROOT)}")
    print(f"baseline -> {BASELINE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
