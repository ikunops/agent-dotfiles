#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
skills 库体检 —— 把账一次算清。

用法
----
    python scripts/audit-skills.py             # 体检（只读，不写任何东西）
    python scripts/audit-skills.py --strict    # 有发现则 exit 1（可挂 push 前钩子 / CI）
    python scripts/audit-skills.py --json      # 机器可读输出

检查项
------
  A 空壳         SKILL.md 0 字节 / 任何 0 字节文件（__init__.py 豁免）/ 顶层目录整个不是 skill
  B frontmatter  活跃层：无 frontmatter / 缺 name / 缺 description / name != 目录名\n                 （库层同类问题只提示、不计入问题）
  C 重名         跨层同名 skill；逐对树哈希判「一致」/「仅行尾不同」/「已分叉」，
                 并按 INDEX.md 的登记层给出「正身应该在哪」
  D 嵌套         skill 内部又套了 skill（vendor 目录夹带的 .claude/skills 等）
  E 语言         正文以中文为主、description 却纯英文（风格割裂）
  F 登记         三层索引（INDEX.md + indexes/*.md）与磁盘双向核对

设计原则：**只读**。本脚本永不修改、删除、移动任何文件 —— 修不修由人决定。

为什么重名要「行尾归一后」再比
------------------------------
本仓库 .gitattributes 规定 *.md/*.py 一律 LF，但工作区常因 Windows 工具回写成 CRLF。
若直接按字节哈希，会把「纯行尾差异」误报成「内容分叉」。所以先 CRLF→LF 再哈希，
并把「仅行尾不同」单列一类：它不是分叉，但仍然是该合并的信号。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

# 控制台编码兜底（Windows GBK 下 emoji 会崩，同 sync-skills-links.py）
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        try:
            _stream.reconfigure(errors="replace")
        except Exception:
            pass

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
INDEX = SKILLS / "INDEX.md"
INDEXES = SKILLS / "indexes"
INDEX_PAGES = {
    "active": INDEXES / "active.md",
    "library": INDEXES / "library.md",
    "external": INDEXES / "external.md",
}
ARCHIVE_LIST = ROOT / "skills-archive" / "_archived_list.json"

CONTAINERS = {"function-specific", "framework-specific", "platform-specific"}
META = ".system"
PRUNE = {".git", "node_modules", "__pycache__", ".venv"}

CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
FM_RE = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n", re.S)
CIRCLED = re.compile(r"^[①②③④⑤⑥⑦⑧⑨⑩]")


def read_text(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""


def norm(b: bytes) -> bytes:
    return b.replace(b"\r\n", b"\n")


def tree_hash(d: Path, normalize: bool = True) -> str:
    h = hashlib.sha256()
    for root, dirs, files in os.walk(d):
        dirs[:] = sorted(x for x in dirs if x not in PRUNE)
        for f in sorted(files):
            p = Path(root) / f
            h.update(os.path.relpath(str(p), str(d)).replace("\\", "/").encode("utf-8"))
            try:
                b = p.read_bytes()
            except Exception:
                b = b""
            h.update(norm(b) if normalize else b)
    return h.hexdigest()[:12]


def parse_fm(p: Path):
    """返回 (name, description, body)。无 frontmatter -> (None, None, text)"""
    txt = read_text(p)
    m = FM_RE.match(txt)
    if not m:
        return None, None, txt
    fm = m.group(1)
    body = txt[m.end():]

    def field(key: str):
        mm = re.search(r"^%s:\s*(.*)$" % key, fm, re.M)
        if not mm:
            return None
        val = mm.group(1).strip()
        if val in (">", ">-", "|", "|-", ">+", "|+"):
            lines = fm.split("\n")
            i = next((i for i, l in enumerate(lines) if re.match(r"^%s:" % key, l)), None)
            if i is None:
                return ""
            buf = []
            for l in lines[i + 1:]:
                if not l.strip():
                    buf.append("")
                    continue
                if not l.startswith((" ", "\t")):
                    break
                buf.append(l.strip())
            return " ".join(x for x in buf if x).strip()
        return val.strip("\"'")

    return field("name"), field("description"), body


def find_skills(root: Path):
    out = []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in PRUNE]
        if "SKILL.md" in files:
            out.append(Path(dirpath))
    return sorted(out)


def expand_shorthand(tok: str):
    """`diagnosing-skills/-commands/-hooks` -> diagnosing-skills / diagnosing-commands / ..."""
    if "/" not in tok:
        return [tok]
    parts = tok.split("/")
    head = parts[0]
    pre = head[:head.rfind("-") + 1] if "-" in head else ""
    out = [head]
    for p in parts[1:]:
        out.append(pre + p.lstrip("-"))
    return out


def parse_library_sections(path: Path):
    """Parse ``**<container>/<group>**（N）`` sections and their leaf names.

    Returns ``(sections, errors)`` where sections maps the repository-relative
    group path to ``{"declared": N, "names": [...], "line": M}``. This keeps
    the middle node honest: a table entry must live under its declared group,
    and the declared count must match the entries actually listed.
    """
    sections = {}
    errors = []
    current = None
    header_re = re.compile(r"^\*\*((?:framework|function|platform)-specific/[^*]+)\*\*（(\d+)）$")
    for lineno, line in enumerate(read_text(path).split("\n"), 1):
        m = header_re.match(line.strip())
        if m:
            current = m.group(1)
            if current in sections:
                errors.append("库层分组重复：%s（第 %d 行）" % (current, lineno))
            sections[current] = {"declared": int(m.group(2)), "names": [], "line": lineno}
            continue
        if current and re.match(r"^\*\*", line.strip()):
            current = None
        if current and line.lstrip().startswith(("- `", "| `")):
            names = page_entries_from_line(line)
            if names:
                sections[current]["names"].extend(names)
    for group, row in sections.items():
        actual = len(row["names"])
        if row["declared"] != actual:
            errors.append("库层分组 %s 声明 %d 个，实际登记 %d 个（第 %d 行）"
                          % (group, row["declared"], actual, row["line"]))
    return sections, errors


def page_entries_from_line(line: str):
    stripped = re.sub(r"[（(][^）)]*[）)]", "", line)
    names = []
    for tok in re.findall(r"`([a-z0-9][a-z0-9._/-]*)`", stripped):
        if tok.endswith((".md", ".py", ".json", ".yaml", ".yml")):
            continue
        names.extend(expand_shorthand(tok))
    return names


def page_entries(path: Path):
    """Return declared skill names from one index page, preserving duplicates."""
    names = []
    for line in read_text(path).split("\n"):
        names.extend(page_entries_from_line(line))
    return names


def index_layers():
    """Parse the root and three internal pages.

    Returns ``(active, library, external, duplicates, tree_errors,
    library_sections)``. A skill is allowed to be listed only once across
    active/library pages. External skills are allowed to overlap neither page
    because they are not repository-owned; their presence is still checked
    separately when present.
    """
    layers = {key: set() for key in INDEX_PAGES}
    duplicates = []
    tree_errors = []
    library_sections = {}

    if not INDEX.exists():
        tree_errors.append({"path": "skills/INDEX.md", "why": "缺少根索引"})
    root_text = read_text(INDEX)
    for key, rel in (("active", "indexes/active.md"), ("library", "indexes/library.md"),
                     ("external", "indexes/external.md")):
        if rel not in root_text.replace("\\", "/"):
            tree_errors.append({"path": "skills/INDEX.md", "why": "根索引未链接 %s" % rel})

    for layer, path in INDEX_PAGES.items():
        if not path.exists():
            tree_errors.append({"path": str(path.relative_to(SKILLS)), "why": "缺少中间索引"})
            continue
        seen = set()
        for name in page_entries(path):
            if name in seen:
                duplicates.append({"name": name, "layer": layer,
                                   "path": str(path.relative_to(SKILLS))})
            seen.add(name)
            layers[layer].add(name)
        if layer == "library":
            library_sections, errors = parse_library_sections(path)
            tree_errors.extend({"path": str(path.relative_to(SKILLS)), "why": msg} for msg in errors)

    overlap = (layers["active"] & layers["library"])
    for name in sorted(overlap):
        duplicates.append({"name": name, "layer": "active+library",
                           "path": "indexes/active.md + indexes/library.md"})

    return (layers["active"], layers["library"], layers["external"],
            duplicates, tree_errors, library_sections)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="有发现则 exit 1")
    ap.add_argument("--json", action="store_true", help="机器可读输出")
    args = ap.parse_args()

    all_skills = find_skills(SKILLS)
    meta = [d for d in all_skills if META in d.relative_to(SKILLS).parts]
    rest = [d for d in all_skills if d not in meta]
    active = [d for d in rest if d.parent == SKILLS]
    library = [d for d in rest if d.parent != SKILLS]

    gate_false = gate_true = gate_missing = 0
    for d in library:
        y = d / "agents" / "openai.yaml"
        if not y.is_file():
            gate_missing += 1
            continue
        m = re.search(r"^\s*allow_implicit_invocation\s*:\s*(\S+)", read_text(y), re.M)
        if not m:
            gate_missing += 1
        elif m.group(1).strip().lower() == "true":
            gate_true += 1
        else:
            gate_false += 1

    (idx_active, idx_library, idx_external, idx_duplicates,
     page_errors, library_sections) = index_layers()
    findings = {"shell": [], "fm": [], "fm_info": [], "dup": [], "nested": [],
                "lang": [], "index": [], "tree": list(page_errors)}
    findings["tree"].extend(
        {"path": r["path"], "why": "%s 重复登记（%s）" % (r["name"], r["layer"])}
        for r in idx_duplicates
    )

    # ---------- A 空壳 ----------
    for d in all_skills:
        sk = d / "SKILL.md"
        try:
            if sk.stat().st_size == 0:
                findings["shell"].append({"path": str(d.relative_to(SKILLS)), "why": "SKILL.md 0 字节"})
        except OSError:
            pass
    for name in sorted(os.listdir(SKILLS)):
        p = SKILLS / name
        if not p.is_dir() or name in CONTAINERS or name in {META, "indexes"}:
            continue
        if not (p / "SKILL.md").exists():
            deep = [x for x in all_skills if p in x.parents]
            why = ("非 skill 目录（%d 层下才有 SKILL.md：%s）"
                   % (len(deep[0].relative_to(p).parts), deep[0].relative_to(p))) if deep else "无 SKILL.md"
            findings["shell"].append({"path": name, "why": why})

    # 全库 0 字节文件（__init__.py 空文件是合法的 Python 包标记，豁免）
    for root, dirs, files in os.walk(SKILLS):
        dirs[:] = [x for x in dirs if x not in PRUNE]
        for f in files:
            if f == "__init__.py":
                continue
            fp = Path(root) / f
            try:
                if fp.stat().st_size == 0:
                    findings["shell"].append({"path": str(fp.relative_to(SKILLS)), "why": "0 字节文件"})
            except OSError:
                pass

    # ---------- B frontmatter ----------
    # 活跃层必须规范（模型直接读它来触发）；库层多为上游原样，name 与目录名不一致属正常，
    # 降级为提示、不当作问题 —— 改了反而跟上游分叉，下次重拷又回来。
    active_set = set(active)
    info = {}
    for d in all_skills:
        name, desc, body = parse_fm(d / "SKILL.md")
        info[d] = (name, desc, body)
        rel = str(d.relative_to(SKILLS))
        key = "fm" if d in active_set else "fm_info"
        if name is None and desc is None:
            findings[key].append({"path": rel, "why": "无 frontmatter"})
            continue
        if not name:
            findings[key].append({"path": rel, "why": "缺 name"})
        if not desc:
            findings[key].append({"path": rel, "why": "缺 description"})
        if name and name != d.name:
            findings[key].append({"path": rel, "why": "name(%s) != 目录名(%s)" % (name, d.name)})

    # ---------- C 重名 ----------
    groups = {}
    for d in rest:
        groups.setdefault(d.name, []).append(d)
    for name, ds in sorted(groups.items()):
        if len(ds) < 2:
            continue
        hashes = {d: tree_hash(d) for d in ds}
        raw = {d: tree_hash(d, normalize=False) for d in ds}
        if len(set(hashes.values())) == 1:
            verdict = "一致"
        elif len(set(raw.values())) == 1:
            verdict = "一致（原始字节也同）"
        else:
            verdict = "已分叉"
        where = []
        if name in idx_active:
            where.append("活跃层")
        if name in idx_library:
            where.append("库层")
        findings["dup"].append({
            "name": name,
            "copies": [str(d.relative_to(SKILLS)) for d in ds],
            "layers": ["活跃层" if d.parent == SKILLS else "库层" for d in ds],
            "hashes": [hashes[d] for d in ds],
            "verdict": verdict,
            "index_says": "/".join(where) if where else "（未登记）",
        })

    # ---------- D 嵌套 ----------
    for d in all_skills:
        for anc in all_skills:
            if anc != d and anc in d.parents:
                findings["nested"].append({
                    "path": str(d.relative_to(SKILLS)),
                    "inside": str(anc.relative_to(SKILLS)),
                })
                break

    # ---------- E 语言 ----------
    for d in active:
        name, desc, body = info[d]
        if not desc or CJK_RE.search(desc):
            continue
        stripped = re.sub(r"\s+", "", body)
        if not stripped:
            continue
        ratio = len(CJK_RE.findall(stripped)) / len(stripped)
        if ratio > 0.15:
            findings["lang"].append({"path": d.name, "body_cjk": round(ratio, 2)})

    # ---------- F INDEX 登记 ----------
    disk = {d.name for d in rest}
    disk_active = {d.name for d in active}
    disk_library = {d.name for d in library}

    # ---------- F2 索引摘要数字 ----------
    # 根页 / 库层页头部写的数量是给人看的导航数字，最容易悄悄过期，单独与磁盘核对。
    index_text = read_text(INDEX)
    for pattern, actual, label in (
        (r"中间节点：(\d+) 个顶层活跃技能", len(active), "活跃层"),
        (r"中间节点：(\d+) 个库层技能", len(library), "库层"),
    ):
        m = re.search(pattern, index_text)
        if m and int(m.group(1)) != actual:
            findings["tree"].append({
                "path": "skills/INDEX.md",
                "why": "%s摘要写 %s 个，磁盘实际 %d 个" % (label, m.group(1), actual),
            })
    m = re.search(r"中间节点：(\d+) 个外部本地依赖", index_text)
    if m and int(m.group(1)) != len(idx_external):
        findings["tree"].append({
            "path": "skills/INDEX.md",
            "why": "外部本地依赖摘要写 %s 个，外部页登记 %d 个" % (m.group(1), len(idx_external)),
        })
    m = re.search(r"库层分类清单（(\d+) 个", read_text(INDEX_PAGES["library"]))
    if m and int(m.group(1)) != len(library):
        findings["tree"].append({
            "path": "skills/indexes/library.md",
            "why": "库层分类清单写 %s 个，磁盘实际 %d 个" % (m.group(1), len(library)),
        })

    for n in sorted((idx_active | idx_library) - disk):
        findings["index"].append({"path": n, "why": "索引登记了但磁盘没有"})
    for n in sorted(disk_active - idx_active - idx_external):
        findings["index"].append({"path": n, "why": "活跃层存在但 indexes/active.md 未登记"})
    for n in sorted(disk_library - idx_library - idx_external):
        findings["index"].append({"path": n, "why": "库层存在但 indexes/library.md 未登记"})
    for n in sorted(idx_active - disk_active):
        findings["index"].append({"path": n, "why": "active 索引登记了但顶层没有"})
    for n in sorted(idx_library - disk_library):
        findings["index"].append({"path": n, "why": "library 索引登记了但分类目录没有"})

    # 叶子路径校验：中间页的 group 必须真的包含对应目录。只比目录名会漏掉
    # “登记在 A 组、实际在 B 组”，这正是平铺索引轻易掩盖的结构漂移。
    actual_library_groups = {}
    for d in library:
        group = str(d.parent.relative_to(SKILLS)).replace("\\", "/")
        actual_library_groups.setdefault(group, set()).add(d.name)
    for group, row in library_sections.items():
        group_names = actual_library_groups.get(group, set())
        for name in row["names"]:
            if name in disk_library and name not in group_names:
                findings["tree"].append({
                    "path": "%s/%s" % (group, name),
                    "why": "索引位置与磁盘叶子不一致",
                })

    # 归档账本也是结构的一部分：JSON 损坏或顺序漂移会让恢复路径静默失效。
    try:
        archived = json.loads(ARCHIVE_LIST.read_text(encoding="utf-8"))
        if not isinstance(archived, list) or not all(isinstance(x, str) for x in archived):
            findings["tree"].append({"path": "skills-archive/_archived_list.json",
                                     "why": "归档清单必须是字符串数组"})
        else:
            if len(archived) != len(set(archived)):
                findings["tree"].append({"path": "skills-archive/_archived_list.json",
                                         "why": "归档清单存在重复项"})
            if archived != sorted(archived):
                findings["tree"].append({"path": "skills-archive/_archived_list.json",
                                         "why": "归档清单未按字典序排列"})
    except FileNotFoundError:
        findings["tree"].append({"path": "skills-archive/_archived_list.json",
                                 "why": "缺少归档清单"})
    except (OSError, ValueError) as exc:
        findings["tree"].append({"path": "skills-archive/_archived_list.json",
                                 "why": "无法解析：%s" % exc})

    total = sum(len(v) for k, v in findings.items() if k != "fm_info")

    if args.json:
        print(json.dumps({"scale": {"active": len(active), "library": len(library), "meta": len(meta),
                                    "gate": {"off": gate_false, "on": gate_true, "missing": gate_missing}},
                          "total_findings": total, "findings": findings},
                         ensure_ascii=False, indent=2))
        return 1 if (args.strict and total) else 0

    W = 78
    print("=" * W)
    print("skills 库体检    root=%s" % SKILLS)
    print("=" * W)
    print("\n【规模】")
    print("  活跃层（顶层平铺，自动触发）  %d" % len(active))
    print("  库存层（分类目录，按需取用）  %d" % len(library))
    print("  .system（客户端官方件）      %d" % len(meta))
    print("  外部本地依赖（不随仓库跟踪）  %d" % len(idx_external))
    print("  库层 gate                    关闭 %d / 放开 %d / 未设 %d" % (gate_false, gate_true, gate_missing))
    print("  三层索引中间页               %d" % len(INDEX_PAGES))
    print("  合计                        %d" % (len(active) + len(library) + len(meta)))

    def sec(title, key, render):
        rows = findings[key]
        print("\n【%s】%s" % (title, "OK 无问题" if not rows else "%d 处" % len(rows)))
        for r in rows:
            print("   " + render(r))

    sec("A 空壳", "shell", lambda r: "X  %-50s %s" % (r["path"], r["why"]))
    sec("B frontmatter（活跃层）", "fm", lambda r: "X  %-50s %s" % (r["path"], r["why"]))
    if findings["fm_info"]:
        print("\n【B' 库层 frontmatter（提示，不计入问题）】%d 处" % len(findings["fm_info"]))
        for r in findings["fm_info"]:
            print("   .  %-50s %s" % (r["path"], r["why"]))

    rows = findings["dup"]
    print("\n【C 重名】%s" % ("OK 无问题" if not rows else "%d 组" % len(rows)))
    if rows:
        print("   %-25s %-7s %-7s %-16s %s" % ("skill", "第1份", "第2份", "比对结果", "INDEX 说正身在"))
        for r in rows:
            flag = "!" if r["verdict"] == "已分叉" else " "
            print("   %s %-24s %-7s %-7s %-16s %s"
                  % (flag, r["name"], r["layers"][0], r["layers"][1], r["verdict"], r["index_says"]))

    sec("D 嵌套", "nested", lambda r: "X  %-50s 套在 %s 里" % (r["path"], r["inside"]))
    sec("E 语言割裂", "lang", lambda r: "X  %-50s 正文中文占比 %.0f%%" % (r["path"], r["body_cjk"] * 100))
    sec("F 三层索引", "index", lambda r: "X  %-50s %s" % (r["path"], r["why"]))
    sec("G 树结构", "tree", lambda r: "X  %-50s %s" % (r["path"], r["why"]))

    print("\n" + "=" * W)
    print("共 %d 处发现。本脚本只读，未改动任何文件。" % total)
    print("=" * W)
    return 1 if (args.strict and total) else 0


if __name__ == "__main__":
    sys.exit(main())
