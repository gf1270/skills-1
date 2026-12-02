#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验 SKILL.md：frontmatter 合法、正文非空、引用的文件真实存在。

用法::

    python3 scripts/validate_skill.py

CI 与提交前都能跑。退出码 0 = 通过，1 = 有问题。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.platform == "win32":
    try:
        import ctypes

        ctypes.windll.kernel32.SetConsoleOutputCP(65001)
    except Exception:  # noqa: BLE001
        pass

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "SKILL.md"
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.S)
REF_RE = re.compile(r"`((?:references|scripts|examples)/[A-Za-z0-9_./-]+)`")


def parse_frontmatter(text: str) -> dict[str, str]:
    m = FM_RE.match(text)
    if not m:
        return {}
    data: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        data[k.strip()] = v.strip().strip('"').strip("'")
    return data


def main() -> int:
    problems: list[str] = []

    if not SKILL.exists():
        print("[FAIL] 找不到 SKILL.md")
        return 1

    text = SKILL.read_text(encoding="utf-8")
    fm = parse_frontmatter(text)

    if not fm:
        problems.append("缺少 YAML frontmatter（文件必须以 --- 开头）")
    else:
        name = fm.get("name", "")
        desc = fm.get("description", "")
        if not name:
            problems.append("frontmatter 缺少 name")
        elif not NAME_RE.match(name):
            problems.append(f"name「{name}」不合法：只能用小写字母、数字、连字符")
        elif len(name) > 64:
            problems.append(f"name 长度 {len(name)}，建议 ≤ 64")

        if not desc:
            problems.append("frontmatter 缺少 description")
        elif len(desc) < 40:
            problems.append(f"description 只有 {len(desc)} 字，太短：要写清「做什么 + 什么时候用」")
        elif len(desc) > 600:
            problems.append(f"description {len(desc)} 字，建议 ≤ 600")

    body = FM_RE.sub("", text, count=1).strip()
    if len(body) < 200:
        problems.append(f"正文只有 {len(body)} 字，太薄")

    missing = []
    for ref in sorted(set(REF_RE.findall(text))):
        if not (ROOT / ref).exists():
            missing.append(ref)
    if missing:
        problems.append("引用了不存在的文件：" + "、".join(missing))

    if problems:
        print("[FAIL] " + f"{len(problems)} 个问题")
        for p in problems:
            print("  - " + p)
        return 1

    print(f"[OK] {fm.get('name')} 校验通过（正文 {len(body)} 字，引用文件齐全）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
