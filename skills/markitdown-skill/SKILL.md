---
name: markitdown-skill
description: "Convert documents to Markdown using Microsoft's MarkItDown CLI (`markitdown`). Supports PDF, Word, PowerPoint, Excel, images (OCR), audio (transcription), HTML, YouTube, and URLs. Use when a user wants to convert a file or URL to Markdown, extract text from PDFs/images, transcribe audio/video, or batch-convert documents."
allowed-tools: Read,Write,Bash,Glob
metadata:
  description_zh: "文档转 Markdown(PDF/Word/PPT/图片OCR/音频转写/网页)"
  description_en: "Convert documents to Markdown (PDF, Word, PPT, images, audio, URLs)"
  version: 1.0.1
  homepage: https://github.com/microsoft/markitdown
  display_name: "markitdown-skill"
  display_name_en: "markitdown-skill"
  visibility: "public"
  icon: "https://codebuddy-platform-1258344699.cos.accelerate.myqcloud.com/public/45edac6b-2078-4678-89f3-6f9800cf5e5f/avatar/skill/au_78915a1e-864.png"
---

# MarkItDown Skill

Documentation and utilities for converting documents to Markdown using Microsoft's [MarkItDown](https://github.com/microsoft/markitdown) library.

> **Note:** This skill provides documentation and a batch script. The actual conversion is done by the `markitdown` CLI/library installed via pip.

## When to Use

**Use markitdown for:**
- 📄 Fetching documentation (README, API docs)
- 🌐 Converting web pages to markdown
- 📝 Document analysis (PDFs, Word, PowerPoint)
- 🎬 YouTube transcripts
- 🖼️ Image text extraction (OCR)
- 🎤 Audio transcription

## Quick Start

```bash
# Convert file to markdown
markitdown document.pdf -o output.md

# Convert URL
markitdown https://example.com/docs -o docs.md
```

## Supported Formats

| Format | Features |
|--------|----------|
| PDF | Text extraction, structure |
| Word (.docx) | Headings, lists, tables |
| PowerPoint | Slides, text |
| Excel | Tables, sheets |
| Images | OCR + EXIF metadata |
| Audio | Speech transcription |
| HTML | Structure preservation |
| YouTube | Video transcription |

## Installation

The skill requires Microsoft's `markitdown` CLI:

```bash
pip install 'markitdown[all]'
```

Or install specific formats only:
```bash
pip install 'markitdown[pdf,docx,pptx]'
```

## Common Patterns

### Fetch Documentation
```bash
markitdown https://github.com/user/repo/blob/main/README.md -o readme.md
```

### Convert PDF
```bash
markitdown document.pdf -o document.md
```

### Batch Convert
```bash
# Using included script
python skills/markitdown-skill/scripts/batch_convert.py docs/*.pdf -o markdown/ -v

# Or shell loop
for file in docs/*.pdf; do
  markitdown "$file" -o "${file%.pdf}.md"
done
```

## Python API

```python
from markitdown import MarkItDown

md = MarkItDown()
result = md.convert("document.pdf")
print(result.text_content)
```

## Troubleshooting

### "markitdown not found"
```bash
pip install 'markitdown[all]'
```

### OCR Not Working
```bash
# Ubuntu/Debian
sudo apt-get install tesseract-ocr

# macOS
brew install tesseract
```

## 边界、失败与验收

**前置**：`markitdown --help` 能跑通说明 CLI 已装；没装按上面 Installation 装。它只是转换器，不负责判断内容对不对。

**不适用 / 注意**：
- 扫描件 PDF / 图片要先 OCR（依赖 tesseract），否则输出为空或乱码 —— 输出为空不等于文件没内容。
- 音频转写依赖外部模型/密钥；复杂表格转 Markdown 会丢结构，重要数据回原文件核对。
- 大文件先转一份或抽样看输出质量，再批量转。

**失败回退**：
- `markitdown not found` → `pip install 'markitdown[all]'`（或按格式装子集）。
- 转换报错 / 输出 0 字节 → 确认输出路径可写、格式支持；仍失败就如实报告，回退到 `pdf` / `docx` 等对应 skill 的读取方式，不要编造内容。

**验收**：
- 输出文件存在且非空；抽看开头 20 行与关键标题是否保留。
- 批量转换报告成功/失败数量与失败文件清单。

## What This Skill Provides

| Component | Source |
|-----------|--------|
| `markitdown` CLI | Microsoft's pip package |
| `markitdown` Python API | Microsoft's pip package |
| `scripts/batch_convert.py` | This skill (utility) |
| Documentation | This skill |

## See Also

- [USAGE-GUIDE.md](references/USAGE-GUIDE.md) - Detailed examples
- [reference.md](references/reference.md) - Full API reference
- [Microsoft MarkItDown](https://github.com/microsoft/markitdown) - Upstream library
