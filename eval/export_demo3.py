"""把 demo3（狗拉窗簾，前 15 秒）做成 benchmark/ 底下的資料包。

demo3 沒有無框的原始影片，所以只有有框版（tracked 影片原樣），不做 inpainting。
格式和 demo1 一樣，可以直接用 benchmark/run_benchmark.py 跑。
用法：
    uv run python eval/export_demo3.py
"""

import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path

EVAL = Path(__file__).resolve().parent
sys.path.insert(0, str(EVAL))
import gemma_eval as ge  # noqa: E402  只借用共用的文字（警報定義、時間列表、v3 框提示）和抽格函式

sys.stdout.reconfigure(encoding="utf-8")
ROOT = EVAL.parent
BENCH = ROOT / "benchmark"
GT = json.loads((EVAL / "demo3_ground_truth.json").read_text(encoding="utf-8"))
DS = GT["dataset"]
VIDEO = ROOT / GT["tracked_video"]
FPS = GT["fps"]
DATA = BENCH / "data" / DS
CASES = BENCH / "cases" / f"{DS}.jsonl"
SIZE = (1280, 720)
OPTIONS = {"temperature": 1.0, "num_ctx": 16384}

# tracked 影片的影格編號（25 fps）
SETS = {
    "kf7": [5, 45, 71, 106, 131, 156, 181],  # keyframes.csv 在前 15 秒內的 7 張（0.2–7.24 s）
    "uniform5": [0, 88, 175, 262, 350],  # 0, 3.5, 7.0, 10.5, 14.0 s（和 demo1 相同時間點）
    "uniform8": [0, 50, 100, 150, 200, 250, 300, 350],  # 每 2 秒一張
    # 事件前參考畫面（片段第一格，0 s，窗簾還正常）+ keyframe。見 eval/demo3_kf7_ablation.md
    "refkf8": [0, 5, 45, 71, 106, 131, 156, 181],  # 參考畫面 + 全部 7 張 keyframe
    "refkf7": [0, 45, 71, 106, 131, 156, 181],  # 參考畫面取代第 1 張 keyframe（0.2 s first_detection）
    # kf7 減量：拿掉 0.2 s（窗簾已歪）和 5.24、6.24 s（和 4.24 s 幾乎一樣）
    "kf4": [45, 71, 106, 181],  # 1.8（剛咬住、窗簾大致正常）、2.84（開始拉）、4.24（拉最開）、7.24（鬆口）
    "kf3": [45, 106, 181],  # 1.8、4.24、7.24
    "refkf4": [0, 71, 106, 181],  # 0 s 參考畫面取代 kf4 的 1.8 s
}
SELECTION_DESC = {
    "kf7": "pipeline 在前 15 秒內的 7 張 keyframe（keyframes.csv）",
    "uniform5": "平均取樣 5 張（0、3.5、7、10.5、14 秒）",
    "uniform8": "每 2 秒取 1 張，共 8 張",
    "refkf8": "事件前參考畫面（片段第一格 0 s）+ 7 張 keyframe，共 8 張",
    "refkf7": "事件前參考畫面（0 s）取代第 1 張 keyframe（0.2 s），共 7 張",
    "kf4": "kf7 減量：1.8、2.84、4.24、7.24 秒（拿掉窗簾已歪的 0.2 秒和重複的 5.24、6.24 秒），共 4 張",
    "kf3": "kf7 減量：1.8、4.24、7.24 秒，共 3 張",
    "refkf4": "事件前參考畫面（0 s）+ 2.84、4.24、7.24 秒，共 4 張",
}

ACTION = ["biting_pulling", "sniffing", "standing", "walking", "running", "jumping", "lying", "not_visible"]
CURTAIN = ["normal", "pulled", "fallen"]
ALERT = ["normal", "warning", "critical"]

# ---------------------------------------------------------------- prompts

SYS_MULTI = f"""你是居家寵物監視器的事件分析模組。你會收到同一支固定鏡頭依時間順序擷取的多張畫面。
{ge._RULE}
欄位定義：
- per_image：每張畫面各一筆，index 從 1 開始，依序填 dog_visible、dog_action、curtain_state。
  - dog_action：biting_pulling＝咬住或拉扯東西；sniffing＝嗅聞；standing＝站著；walking＝走動；running＝奔跑；jumping＝跳；lying＝趴著或躺著；not_visible＝看不到狗；unclear＝這張畫面單獨看無法判斷。
  - curtain_state：normal＝窗簾正常垂掛；pulled＝窗簾被拉離原位；fallen＝窗簾或窗簾桿掉下來；unclear＝這張畫面單獨看無法判斷。
- dog_pulled_curtain：整段期間狗是否曾咬住或拉扯窗簾。
- curtain_fallen：窗簾或窗簾桿是否被扯下、掉落或撕破。
- still_pulling_at_end：最後一張畫面時，狗是否還在拉扯窗簾。
- keywords：從清單中選出所有符合的事件標籤。
{ge.ALERT_DEF}
- report：用繁體中文、60 字內，依時間順序回報發生了什麼事。"""

SYS_SINGLE = f"""你是居家寵物監視器的影像分析模組。每次只會收到一張監視器畫面。
{ge._RULE}
欄位定義：
- dog_visible：畫面中看得到狗（模糊或很小也算）。
- dog_action：狗正在做的動作；biting_pulling＝咬住或拉扯東西。
- curtain_state：normal＝窗簾正常垂掛；pulled＝窗簾被拉離原位；fallen＝窗簾或窗簾桿掉下來。
- object_damaged：是否看得到東西損壞（例如撕破、掉落、翻倒）。
{ge.ALERT_DEF}
- report：用繁體中文、30 字內，一句話回報畫面狀況。"""

# v3＝v2 再加一句框的說明（和 demo1 的 v3 同一句）。demo3 的兩個框都是狗，這句話成立
SYS_MULTI_V3 = SYS_MULTI.replace(ge._RULE, ge._RULE + "\n" + ge.BOX_HINT)
SYS_SINGLE_V3 = SYS_SINGLE.replace(ge._RULE, ge._RULE + "\n" + ge.BOX_HINT)
assert ge.BOX_HINT in SYS_MULTI_V3 and ge.BOX_HINT in SYS_SINGLE_V3
MULTI_PROMPTS = [("struct_v2", SYS_MULTI), ("struct_v3", SYS_MULTI_V3)]
SINGLE_PROMPTS = [("single_v2", SYS_SINGLE), ("single_v3", SYS_SINGLE_V3)]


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
                        "dog_action": {"type": "string", "enum": ACTION + ["unclear"]},
                        "curtain_state": {"type": "string", "enum": CURTAIN + ["unclear"]},
                    },
                    "required": ["index", "dog_visible", "dog_action", "curtain_state"],
                },
            },
            "dog_pulled_curtain": {"type": "boolean"},
            "curtain_fallen": {"type": "boolean"},
            "still_pulling_at_end": {"type": "boolean"},
            "keywords": {"type": "array", "items": {"type": "string", "enum": GT["keywords"]}},
            "alert_level": {"type": "string", "enum": ALERT},
            "report": {"type": "string"},
        },
        "required": [
            "per_image", "dog_pulled_curtain", "curtain_fallen",
            "still_pulling_at_end", "keywords", "alert_level", "report",
        ],
    }


SCHEMA_SINGLE = {
    "type": "object",
    "properties": {
        "dog_visible": {"type": "boolean"},
        "dog_action": {"type": "string", "enum": ACTION},
        "curtain_state": {"type": "string", "enum": CURTAIN},
        "object_damaged": {"type": "boolean"},
        "alert_level": {"type": "string", "enum": ALERT},
        "report": {"type": "string"},
    },
    "required": ["dog_visible", "dog_action", "curtain_state", "object_damaged", "alert_level", "report"],
}

# 程式推導：從逐張答案推出事件欄位
_PULLED = {"op": "or", "of": [{"op": "any", "where": {"curtain_state": ["pulled"]}},
                              {"op": "any", "where": {"dog_action": ["biting_pulling"]}}]}
_FALLEN = {"op": "any", "where": {"curtain_state": ["fallen"]}}
DERIVATION = {
    "note": "任一張窗簾 pulled 或狗 biting_pulling → 有拉；任一張 fallen → 掉下；最後一張 biting_pulling → 還在拉；"
            "警報：掉下 critical、有拉 warning、否則 normal",
    "rules": {
        "dog_pulled_curtain": _PULLED,
        "curtain_fallen": _FALLEN,
        "still_pulling_at_end": {"op": "last", "where": {"dog_action": ["biting_pulling"]}},
        "alert_level": {"op": "level", "levels": [["critical", _FALLEN], ["warning", _PULLED]], "default": "normal"},
    },
}


# ---------------------------------------------------------------- ground truth


def overlay(n):
    if n in GT["overlay"]["no_box_frames"]:
        return "沒有框，只有左上角 No pet detected 文字（畫面整片偏綠：攝影機剛啟動）"
    if n in GT["overlay"]["two_box_frames"]:
        return "2 個橘色偵測框（主角狗 + 左下角第二隻狗）+ 左上角 Pet detected 文字"
    return "1 個橘色偵測框（主角狗）+ 左上角 Pet detected 文字"


def per_image_gt(t):
    for w in GT["per_image_windows"]["windows"]:
        if t < w["until"]:
            return {"dog_action": w["dog_action"], "curtain_state": w["curtain_state"]}
    raise ValueError(t)


def multi_gt(ts):
    return {
        "fields": {k: [v] for k, v in GT["event"].items()},
        "field_groups": {"perception": GT["perception"], "inference": GT["inference"]},
        "per_image": [per_image_gt(t) for t in ts],
        "keywords_required": GT["keywords_required"],
        "keywords_allowed": GT["keywords_allowed"],
        "keywords_forbidden": GT["keywords_forbidden"],
        "annotation": GT["annotation"],
    }


def single_gt(f):
    return {
        "fields": {
            "dog_visible": [True],
            "dog_action": f["dog_action"],
            "curtain_state": f["curtain_state"],
            "object_damaged": [False],
            "alert_level": f["alert_level"],
        },
        "scene_note": f["note"],
        "annotation": GT["annotation"],
    }


# ---------------------------------------------------------------- build


def grab(n, rel):
    out = DATA / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists():
        ge.ffmpeg_frame(VIDEO, n, out, scale=SIZE)
    return str(out.relative_to(BENCH)).replace("\\", "/")


SOURCE = {"tracked_video": GT["tracked_video"], "raw_video": None, "fps": FPS,
          "window_s": GT["window_s"], "note": GT["raw_video_note"]}


def build_cases():
    cases = []
    for base, frames in SETS.items():
        strat = f"{base}_bbox"
        ts = [round(n / FPS, 2) for n in frames]
        imgs = [{"path": grab(n, f"images/{strat}/{i:02d}_t{t:05.2f}.jpg"), "t": t,
                 "tracked_frame": n, "overlay": overlay(n)}
                for i, (n, t) in enumerate(zip(frames, ts), 1)]
        paths = [im["path"] for im in imgs]
        common = {
            "suite": "multi_image_event", "dataset": DS, "selection": base,
            "selection_desc": SELECTION_DESC[base], "variant": "bbox", "n_images": len(imgs),
            "images": imgs, "source": SOURCE, "recommended_options": OPTIONS,
        }
        for pname, system in MULTI_PROMPTS:
            cases.append({
                "id": f"{DS}/multi/{strat}/{pname}", **common, "prompt": pname,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": ge.user_multi(ts), "images": paths},
                ],
                "response_schema": schema_multi(len(imgs)),
                "scoring": "accepted_values",
                "ground_truth": multi_gt(ts),
                "derivation": DERIVATION,
            })
        if base == "kf7":
            cases.append({
                "id": f"{DS}/multi/{strat}/open", **common, "prompt": "open",
                "messages": [{"role": "user", "content": ge.user_open(ts), "images": paths}],
                "response_schema": None,
                "scoring": "regex",
                "ground_truth": {"regex_checks": GT["open_checks"], "regex_forbidden": GT["open_forbidden"],
                                 "annotation": GT["annotation"]},
            })

    for i, f in enumerate(GT["frames_0.5s"], 1):
        n = round(f["t"] * FPS)
        path = grab(n, f"images/single_frames_0.5s/f_{i:02d}_t{f['t']:04.1f}.jpg")
        for pname, system in SINGLE_PROMPTS:
            cases.append({
                "id": f"{DS}/single/t{f['t']:04.1f}/{pname}", "suite": "single_frame", "dataset": DS,
                "variant": "tracked", "n_images": 1,
                "images": [{"path": path, "t": f["t"], "tracked_frame": n, "overlay": overlay(n)}],
                "source": SOURCE, "recommended_options": OPTIONS, "prompt": pname,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": f"這張畫面的時間是 t={f['t']:.1f}s。請分析並填寫 JSON。", "images": [path]},
                ],
                "response_schema": SCHEMA_SINGLE,
                "scoring": "accepted_values",
                "ground_truth": single_gt(f),
            })
    return cases


def main():
    if DATA.exists():
        shutil.rmtree(DATA)
    CASES.parent.mkdir(parents=True, exist_ok=True)
    cases = build_cases()
    CASES.write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in cases) + "\n", encoding="utf-8")

    prompts = DATA / "prompts"
    prompts.mkdir(exist_ok=True)
    for name, text in [("system_multi_struct_v2.txt", SYS_MULTI), ("system_multi_struct_v3.txt", SYS_MULTI_V3),
                       ("system_single_v2.txt", SYS_SINGLE), ("system_single_v3.txt", SYS_SINGLE_V3)]:
        (prompts / name).write_text(text, encoding="utf-8")
    kf_ts = [round(n / FPS, 2) for n in SETS["kf7"]]
    (prompts / "user_templates.txt").write_text(
        "[multi struct]\n" + ge.user_multi(kf_ts) + "\n\n"
        "[multi open]\n" + ge.user_open(kf_ts) + "\n\n"
        "[single]\n這張畫面的時間是 t=0.0s。請分析並填寫 JSON。\n", encoding="utf-8")
    (prompts / "schema_multi_n7.json").write_text(json.dumps(schema_multi(7), ensure_ascii=False, indent=2), encoding="utf-8")
    (prompts / "schema_single.json").write_text(json.dumps(SCHEMA_SINGLE, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.copy2(EVAL / "demo3_ground_truth.json", DATA / "ground_truth_source.json")

    by_suite = defaultdict(int)
    for c in cases:
        by_suite[c["suite"]] += 1
    print(f"cases: {len(cases)} {dict(by_suite)} -> {CASES.relative_to(ROOT)}")
    print(f"images: {len(list(DATA.rglob('*.jpg')))} -> {DATA.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
