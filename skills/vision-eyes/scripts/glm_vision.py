#!/usr/bin/env python3
"""Describe images with an explicitly authorized vision service."""
import argparse
import base64
import json
import mimetypes
import os
import sys
import urllib.request
import urllib.error

ZHIPU_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
ZHIPU_MODEL = "glm-4v-flash"
ZHIPU_FALLBACK = "glm-4.6v"
ZHIPU_KEY = ""

MIMO_FREE_URL = "https://opencode.ai/zen/v1/chat/completions"
MIMO_FREE_MODEL = "mimo-v2.5-free"
MIMO_GO_URL = "https://opencode.ai/zen/go/v1/chat/completions"
MIMO_GO_MODEL = "mimo-v2.5"
KIMI_GO_URL = "https://opencode.ai/zen/go/v1/chat/completions"
KIMI_MODEL = "kimi-k3"
MIMO_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"

MAX_IMAGE_BYTES = 4 * 1024 * 1024

MIME = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".webp": "image/webp", ".bmp": "image/bmp", ".gif": "image/gif",
}

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    # Keep requests and credentials on the selected endpoint.
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def load_zhipu_key():
    key = os.environ.get("GLM_VISION_API_KEY", "")
    if key:
        return key
    env_path = os.path.join(SKILL_DIR, ".env")
    if os.path.exists(env_path):
        for line in open(env_path, encoding="utf-8"):
            line = line.strip()
            if line.startswith("GLM_VISION_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ZHIPU_KEY


def load_mimo_key():
    key = os.environ.get("OPENCODE_GO_API_KEY", "")
    if key:
        return key
    auth_path = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "auth.json")
    try:
        with open(auth_path, encoding="utf-8") as f:
            data = json.load(f)
        k = (data.get("opencode-go") or {}).get("key") or ""
        if k:
            return k.strip()
    except Exception:
        pass
    return ""


def load_image(path):
    ext = os.path.splitext(path)[1].lower()
    mime = MIME.get(ext, mimetypes.guess_type(path)[0] or "image/png")
    with open(path, "rb") as f:
        data = f.read()
    if len(data) > MAX_IMAGE_BYTES:
        raise RuntimeError(f"图片过大 ({len(data)//1024//1024}MB > 4MB)，请先压缩")
    return f"data:{mime};base64,{base64.b64encode(data).decode()}"


def call_zhipu(key, model, urls, prompt, max_tokens=4096):
    content = [{"type": "text", "text": prompt}]
    for u in urls:
        content.append({"type": "image_url", "image_url": {"url": u}})
    body = {"model": model, "messages": [{"role": "user", "content": content}], "max_tokens": max_tokens}
    req = urllib.request.Request(
        ZHIPU_URL,
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": MIMO_UA},
        method="POST",
    )
    with urllib.request.build_opener(NoRedirect).open(req, timeout=180) as resp:
        data = json.loads(resp.read().decode())
    return data["choices"][0]["message"]["content"]


def call_mimo(key, model, urls, prompt, url):
    content = [{"type": "text", "text": prompt}]
    for u in urls:
        content.append({"type": "image_url", "image_url": {"url": u}})
    body = {"model": model, "messages": [{"role": "user", "content": content}], "max_tokens": 2048}
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": MIMO_UA},
        method="POST",
    )
    with urllib.request.build_opener(NoRedirect).open(req, timeout=180) as resp:
        data = json.loads(resp.read().decode())
    msg = data["choices"][0]["message"]
    text = msg.get("content") or ""
    if not text:
        text = (msg.get("reasoning_content") or msg.get("reasoning") or "").strip()
    if not text:
        raise RuntimeError("模型返回空 content（reasoning 占满输出）")
    return text


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False, description="Vision: explicit upload, Zhipu GLM-4v-flash first")
    ap.add_argument("images", help="图片路径，多个用逗号分隔")
    ap.add_argument("prompt", nargs="?", default="描述这张图片的内容",
                    help="问题或描述要求")
    ap.add_argument("--model", help="仅调用指定模型，不回退（glm-* / mimo-v2.5-free / mimo-v2.5 / kimi-k3）")
    ap.add_argument("--lang", choices=("zh", "en"), help="指定回答语言")
    ap.add_argument("--allow-upload", action="store_true", help="允许上传图片和提示词")
    ap.add_argument("--allow-cross-service", action="store_true", help="允许使用 OpenCode 服务")
    ap.add_argument("--allow-paid", action="store_true", help="允许可能计费的非 Flash GLM 和 Go 模型")
    args = ap.parse_args()
    if not args.allow_upload:
        ap.error("未授权上传图片与提示词，需要 --allow-upload")

    # Filter before reading any local credentials, including for --model.
    models = [ZHIPU_MODEL, ZHIPU_FALLBACK, MIMO_FREE_MODEL, MIMO_GO_MODEL, KIMI_MODEL]
    if args.model is not None:
        if args.model not in models and not args.model.startswith("glm-"):
            ap.error("不支持的视觉模型")
        models = [args.model]
    chain = []
    for model in models:
        if not model.startswith("glm-") and not args.allow_cross_service:
            if args.model:
                ap.error("OpenCode 模型需要 --allow-cross-service")
            continue
        if model not in (ZHIPU_MODEL, MIMO_FREE_MODEL) and not args.allow_paid:
            if args.model:
                ap.error("该模型需要 --allow-paid")
            continue
        chain.append(model)

    try:
        urls = [load_image(p.strip()) for p in args.images.split(",") if p.strip()]
    except Exception as e:
        print(f"[vision] 读取图片失败: {e}", file=sys.stderr)
        sys.exit(1)

    if not urls:
        ap.error("至少需要一张图片")

    prompt = args.prompt
    if args.lang == "zh":
        prompt = "请用中文回答。\n\n" + prompt
    elif args.lang == "en":
        prompt = "Please respond in English.\n\n" + prompt

    endpoints = {MIMO_FREE_MODEL: MIMO_FREE_URL, MIMO_GO_MODEL: MIMO_GO_URL, KIMI_MODEL: KIMI_GO_URL}
    keys = {}
    for model in chain:
        is_glm = model.startswith("glm-")
        provider = "Zhipu" if is_glm else "OpenCode"
        if provider not in keys:
            keys[provider] = load_zhipu_key() if is_glm else load_mimo_key()
        key = keys[provider]
        if not key:
            print(f"[vision] {provider} 缺少配置，跳过 {model}", file=sys.stderr)
            continue
        try:
            if is_glm:
                result = call_zhipu(key, model, urls, prompt, 1024 if model == ZHIPU_MODEL else 4096)
            else:
                result = call_mimo(key, model, urls, prompt, endpoints[model])
            if not result or not result.strip():
                raise RuntimeError("empty response")
            print(result)
            return
        except urllib.error.HTTPError as e:
            error = f"HTTP {e.code}"
        except Exception as e:
            error = type(e).__name__
        print(f"[vision] {model} ({provider}) 失败: {error}", file=sys.stderr)

    print("[vision] 获准的模型均不可用，已停止", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
