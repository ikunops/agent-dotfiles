---
name: vision-eyes
description: Describe images, screenshots and UI for text-only models via Zhipu GLM after upload approval. 看图、读图、识别截图、分析 UI。离线或禁止外发时只做本地处理。
---

# Vision Eyes

## 先判断能否外发

- 离线、含未脱敏敏感信息或未获外发授权时，停止在线识别。可用 [vision-tools](../vision-tools/SKILL.md) 的 `crop`、`trace`、像素差在本地处理。它的 `glance`、`ground`、`detect` 会访问所配置的 API。
- 确认允许发送哪些图片和问题、收件服务及费用范围，再传对应开关。脚本默认拒绝上传。使用 Base64 编码并不会隐藏图中信息。每次请求都会发送所选的**全部图片和提示词**。
- 这些开关只控制 `scripts/glm_vision.py`。独立的 OpenCode 图片改写插件可在技能运行前联网，离线任务应事先设置 `VISION_REWRITE=off`。

## 联网模型顺序

所有请求都需要 `--allow-upload`。按表从上到下跳过未授权或缺配置的模型，成功即停。只允许上传时仅尝试第一项。模型名及服务定价可能变化，使用前核对账户费率，无法确认免费且不允许发生费用时不要联网。

| 顺序 | 模型 | 服务 | 额外许可 |
|---|---|---|---|
| 1 | `glm-4v-flash` | 智谱 open.bigmodel.cn | 无 |
| 2 | `glm-4.6v` | 智谱，按可能计费处理 | `--allow-paid` |
| 3 | `mimo-v2.5-free` | OpenCode Zen，跨服务 | `--allow-cross-service` |
| 4 | `mimo-v2.5` | OpenCode Go，跨服务且可能计费 | `--allow-cross-service` 和 `--allow-paid` |
| 5 | `kimi-k3` | OpenCode Go，跨服务且可能计费 | `--allow-cross-service` 和 `--allow-paid` |

智谱优先读环境变量 `GLM_VISION_API_KEY`，其次读技能目录下本机的 `.env`。仅在尝试 OpenCode 时读 `OPENCODE_GO_API_KEY` 或本机 OpenCode 授权文件。配置存在不代表已获许可。

## 用法

在技能目录运行。仅在获准向智谱上传后使用以下示例。

```bash
python3 scripts/glm_vision.py --allow-upload screenshot.png "用中文描述布局、文字和元素位置"
python3 scripts/glm_vision.py --allow-upload --model glm-4v-flash a.png,b.png "比较两张图"
```

- `--model` 只尝试指定模型，仍检查表中许可。其他 `glm-*` 也需计费许可。可用 `--lang zh` 或 `--lang en` 指定语言。
- 多图路径用逗号分隔。支持 PNG、JPEG、WebP、BMP、GIF。单张超过 4 MiB 时脚本拒绝发送，需先在本地压缩。
- 每个候选最多请求一次，拒绝自动重定向。成功时打印描述。失败时报告缺项或错误类型及未验证范围，不猜测内容，不扩大授权重试。
