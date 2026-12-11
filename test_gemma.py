"""Gemma 4 E2B / E4B 本地測試腳本（透過 Ollama）。

用法：
    uv run test_gemma.py                    # 兩個模型都跑：文字 + 圖片測試
    uv run test_gemma.py --model gemma4:e4b # 只跑指定模型
    uv run test_gemma.py --image path.jpg   # 指定要測的圖片
    uv run test_gemma.py --think            # 開啟 thinking 模式（預設關閉，速度較快）
"""

import argparse
import glob
import os
import sys

import ollama

MODELS = ["gemma4:e2b", "gemma4:e4b"]
HERE = os.path.dirname(os.path.abspath(__file__))

TEXT_PROMPT = "請用繁體中文，用三句話解釋什麼是邊緣 AI（Edge AI）。"
IMAGE_PROMPT = "請用繁體中文描述這張圖片中的場景與主要物體，越具體越好。"


def default_image() -> str | None:
    frames = sorted(glob.glob(os.path.join(HERE, "demo*", "key_frames", "*.jpg")))
    return frames[0] if frames else None


def run(model: str, prompt: str, think: bool, image: str | None = None) -> None:
    msg = {"role": "user", "content": prompt}
    if image:
        msg["images"] = [image]
    resp = ollama.chat(model=model, messages=[msg], think=think)

    if think and resp.message.thinking:
        print(f"[thinking]\n{resp.message.thinking}\n[/thinking]")
    print(resp.message.content.strip())

    # Ollama 回傳的時間單位是 ns
    load_s = (resp.load_duration or 0) / 1e9
    prompt_n = resp.prompt_eval_count or 0
    prompt_s = (resp.prompt_eval_duration or 0) / 1e9
    gen_n = resp.eval_count or 0
    gen_s = (resp.eval_duration or 0) / 1e9
    print(
        f"\n  -> 載入 {load_s:.2f}s | 輸入 {prompt_n} tokens "
        f"({prompt_n / prompt_s if prompt_s else 0:.0f} tok/s) | "
        f"生成 {gen_n} tokens ({gen_n / gen_s if gen_s else 0:.1f} tok/s)"
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=MODELS, help="只測試單一模型")
    ap.add_argument("--image", help="要測試的圖片路徑（預設取第一張 keyframe）")
    ap.add_argument("--think", action="store_true", help="開啟 thinking 模式")
    args = ap.parse_args()

    try:
        installed = {m.model for m in ollama.list().models}
    except Exception as e:  # Ollama 服務沒開
        print(f"無法連到 Ollama（請先開啟 Ollama 應用程式）：{e}")
        return 1

    image = args.image or default_image()
    for model in [args.model] if args.model else MODELS:
        print("=" * 70)
        print(f"模型：{model}")
        if model not in installed:
            print(f"  尚未下載，請執行：ollama pull {model}")
            continue

        print("-" * 70 + "\n[文字測試]")
        run(model, TEXT_PROMPT, args.think)

        if image:
            print("-" * 70 + f"\n[圖片測試] {os.path.relpath(image, HERE)}")
            run(model, IMAGE_PROMPT, args.think, image=image)
    return 0


if __name__ == "__main__":
    sys.exit(main())
