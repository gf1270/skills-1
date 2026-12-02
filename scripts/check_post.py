#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发布前体检：字数 / 标签 / 极限词 / 导流词 / 结构。

用法:
    python3 scripts/check_post.py --platform xhs --file examples/demo-xhs.md
    python3 scripts/check_post.py --platform wechat --title "标题" --body-file body.txt
    python3 scripts/check_post.py --platform xhs --file draft.md --json

草稿格式（--file）::

    TITLE: 标题
    TAGS: 标签1, 标签2
    ---
    正文……

TITLE / TAGS 可以省略；省略 TAGS 时会从正文自动提取 #话题。

退出码: 0 = 无 ERROR（可能有 WARN）；1 = 有 ERROR。
"""
from __future__ import annotations

import argparse
import json
import re
import sys

if sys.platform == "win32":  # 让 cmd / conhost 正确显示中文
    try:
        import ctypes

        ctypes.windll.kernel32.SetConsoleOutputCP(65001)
    except Exception:  # noqa: BLE001
        pass

PLATFORMS = {
    "xhs": dict(label="小红书", title_max=20, title_min=4, body_max=1000, tags_min=3, tags_max=10),
    "wechat": dict(label="公众号", title_max=64, title_min=5, body_max=20000, tags_min=0, tags_max=0),
    "shipinhao": dict(label="视频号", title_max=16, title_min=4, body_max=1000, tags_min=1, tags_max=10),
    "moments": dict(label="朋友圈", title_max=0, title_min=0, body_max=1000, tags_min=0, tags_max=0),
    "feishu": dict(label="飞书群", title_max=40, title_min=2, body_max=4000, tags_min=0, tags_max=0),
    "dingtalk": dict(label="钉钉群", title_max=40, title_min=2, body_max=4000, tags_min=0, tags_max=0),
    "wecom": dict(label="企微群", title_max=40, title_min=2, body_max=4000, tags_min=0, tags_max=0),
}

# 广告法第九条相关的绝对化用语。命中按 WARN：商业内容必须改写，个人分享也建议避开。
LIMIT_WORDS = [
    "最好", "最佳", "最强", "最优", "最低价", "最高级", "第一品牌", "全网第一",
    "销量第一", "国家级", "世界级", "顶级", "极致", "唯一", "首个", "独家",
    "万能", "永久", "百分百", "100%", "绝对", "史上最", "前所未有", "绝无仅有",
]

# 功效/收益承诺。命中按 ERROR：这是审核与法律的高风险区。
CLAIM_WORDS = [
    "根治", "治愈", "药到病除", "包治", "立竿见影", "永不复发",
    "稳赚", "保本", "零风险", "无风险", "保过", "保分", "包过",
    "7天瘦", "三天瘦", "月瘦", "躺瘦", "不反弹",
]

# 小红书 / 视频号 的站外导流词
OFFSITE_HARD = ["加微信", "加我微信", "微信号", "vx", "二维码", "淘宝", "拼多多", "下单链接"]
OFFSITE_SOFT = ["私信", "主页", "公众号", "链接", "评论区见"]

EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U00002B00-\U00002BFF]"
)
TAG_RE = re.compile(r"#([^\s#\[\]【】，,。]+)")
CTA_WORDS = ["收藏", "评论", "关注", "回复", "领取", "私信", "转发", "在看", "点赞", "留言", "码住", "戳"]


def parse_draft(text: str) -> tuple[str, list[str], str]:
    """解析 TITLE/TAGS 头 + 正文。"""
    title, tags = "", []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^\s*(?:TITLE|标题)\s*[:：]\s*(.+?)\s*$", line, re.I)
        if m:
            title = m.group(1)
            i += 1
            continue
        m = re.match(r"^\s*(?:TAGS|标签)\s*[:：]\s*(.+?)\s*$", line, re.I)
        if m:
            tags = [t.strip().lstrip("#") for t in re.split(r"[,，、\s]+", m.group(1)) if t.strip()]
            i += 1
            continue
        if line.strip() == "---":
            i += 1
        break

    body = "\n".join(lines[i:]).strip()
    if not tags:
        found = TAG_RE.findall(body)
        if found:
            tags = found
            body = TAG_RE.sub("", body).strip()
    return title, tags, body


def _char_count(text: str) -> int:
    return len(re.sub(r"\s", "", text))


def run_checks(platform: str, title: str, tags: list[str], body: str) -> list[tuple[str, str]]:
    cfg = PLATFORMS[platform]
    issues: list[tuple[str, str]] = []

    # ---- 标题 ----
    if cfg["title_max"] > 0:
        if not title:
            issues.append(("ERROR", "标题为空：该平台必须有标题"))
        else:
            n = len(title)
            if n > cfg["title_max"]:
                issues.append(("ERROR", f"标题 {n} 字，超出上限 {cfg['title_max']}（要删 {n - cfg['title_max']} 字）"))
            elif n < cfg["title_min"]:
                issues.append(("WARN", f"标题只有 {n} 字，信息量可能不足"))

    # ---- 正文长度 ----
    blen = _char_count(body)
    if blen == 0:
        issues.append(("ERROR", "正文为空"))
    elif blen > cfg["body_max"]:
        issues.append(("ERROR", f"正文 {blen} 字（不计空格），超出上限 {cfg['body_max']}"))

    # ---- 标签 ----
    if cfg["tags_max"] > 0:
        if len(tags) < cfg["tags_min"]:
            issues.append(("WARN", f"话题标签 {len(tags)} 个，建议至少 {cfg['tags_min']} 个"))
        if len(tags) > cfg["tags_max"]:
            issues.append(("ERROR", f"话题标签 {len(tags)} 个，超出上限 {cfg['tags_max']}"))

    # ---- 用词风险 ----
    low = (title + " " + body).lower()
    limit_hit = sorted({w for w in LIMIT_WORDS if w.lower() in low})
    if limit_hit:
        issues.append(("WARN", "疑似广告法绝对化用语：" + "、".join(limit_hit) + "（商业内容必须改写）"))
    claim_hit = sorted({w for w in CLAIM_WORDS if w.lower() in low})
    if claim_hit:
        issues.append(("ERROR", "效果承诺 / 医疗金融承诺：" + "、".join(claim_hit) + "（删掉重写）"))

    # ---- 站外导流（仅小红书、视频号） ----
    if platform in ("xhs", "shipinhao"):
        hard = sorted({w for w in OFFSITE_HARD if w.lower() in low})
        if hard:
            issues.append(("ERROR", "站外导流高风险词：" + "、".join(hard) + "（会被限流）"))
        soft = sorted({w for w in OFFSITE_SOFT if w.lower() in low})
        if soft:
            issues.append(("WARN", "站外导流相关词：" + "、".join(soft) + "（别指向具体平台/账号）"))

    # ---- 结构 ----
    paras = [p.strip() for p in body.splitlines() if p.strip()]
    if len(paras) < 3:
        issues.append(("WARN", "段落少于 3 段：手机上会是一大坨字，读者划走"))
    head = "".join(paras[:2])
    if platform in ("xhs", "wechat", "shipinhao") and len(head) > 60:
        issues.append(("WARN", f"前两行 {len(head)} 字，超过 60 字，开头大概率留不住人"))
    if body and not re.search(r"\d", body):
        issues.append(("WARN", "全文没有数字：至少加 1 个具体数字（价格/天数/次数/对比值）"))
    if body and not any(w in body for w in CTA_WORDS):
        issues.append(("WARN", "没有明确 CTA：告诉读者下一步做什么（收藏 / 评论关键词 / 点主页）"))
    emo = len(EMOJI_RE.findall(body))
    if blen and emo * 50 > blen:
        issues.append(("WARN", f"emoji {emo} 个 / 正文 {blen} 字，密度过高（建议每 50 字不超过 1 个）"))

    return issues


def render(platform: str, title: str, tags: list[str], body: str,
           issues: list[tuple[str, str]]) -> str:
    cfg = PLATFORMS[platform]
    errors = [i for i in issues if i[0] == "ERROR"]
    warns = [i for i in issues if i[0] == "WARN"]
    blen = _char_count(body)
    lines = [
        f"平台：{cfg['label']}（标题≤{cfg['title_max'] or '—'} · 正文≤{cfg['body_max']} · 标签 {cfg['tags_min']}-{cfg['tags_max'] or '—'}）",
        f"字数：标题 {len(title)} · 正文 {blen} · 标签 {len(tags)}",
        f"结果：ERROR {len(errors)} / WARN {len(warns)}",
        "",
    ]
    if not issues:
        lines.append("[OK] 全部通过，可以发。")
    for level in ("ERROR", "WARN"):
        for lvl, msg in issues:
            if lvl == level:
                lines.append(f"[{lvl}] {msg}")
    if errors:
        lines.append("")
        lines.append("=> 有 ERROR，改完再发。")
    return "\n".join(lines)


def _selftest() -> int:
    good = "TITLE: 3天便当清单\nTAGS: 减脂, 便当, 上班族\n---\n周三早上7点，我只花了12分钟装好三盒饭。\n\n第一天：鸡胸+西兰花，前一晚腌好。\n第二天：牛肉卷+彩椒，微波3分钟。\n第三天：虾仁滑蛋，冷冻虾解冻即可。\n\n想要清单的评论区回「便当」，我发你表格。"
    bad = "TITLE: 全网第一的减肥神器！7天瘦10斤不反弹\nTAGS: 减肥\n---\n姐妹们谁懂啊，加微信领取，绝对有效，根治肥胖。"
    ok = run_checks("xhs", *parse_draft(good))
    ng = run_checks("xhs", *parse_draft(bad))
    problems = []
    if any(l == "ERROR" for l, _ in ok):
        problems.append("好稿被判 ERROR")
    if not any(l == "ERROR" for l, _ in ng):
        problems.append("坏稿没被判 ERROR")
    if problems:
        print("[SELFTEST FAIL] " + "; ".join(problems))
        return 1
    print("[SELFTEST OK] 好稿通过，坏稿被拦。")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="中文内容发布前体检")
    ap.add_argument("--platform", choices=sorted(PLATFORMS), help="目标平台")
    ap.add_argument("--file", help="草稿文件（TITLE/TAGS + 正文）")
    ap.add_argument("--title", default="", help="标题（与 --file 二选一）")
    ap.add_argument("--body-file", help="正文文件（与 --file 二选一）")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--out", help="把报告写成 UTF-8 文件（避免 Windows 控制台乱码）")
    ap.add_argument("--selftest", action="store_true", help="自检")
    args = ap.parse_args(argv)

    if args.selftest:
        return _selftest()
    if not args.platform:
        ap.error("需要 --platform")

    if args.file:
        text = open(args.file, encoding="utf-8-sig").read()
        title, tags, body = parse_draft(text)
    else:
        title = args.title
        body = open(args.body_file, encoding="utf-8-sig").read() if args.body_file else ""
        tags = TAG_RE.findall(body)

    issues = run_checks(args.platform, title, tags, body)
    if args.json:
        text = json.dumps(
            {"platform": args.platform, "title": title, "tags": tags,
             "chars": {"title": len(title), "body": _char_count(body)},
             "issues": [{"level": l, "message": m} for l, m in issues]},
            ensure_ascii=False, indent=2)
    else:
        text = render(args.platform, title, tags, body, issues)

    if args.out:
        from pathlib import Path

        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(f"[OK] 已写入 {args.out}")
    else:
        print(text)
    return 1 if any(l == "ERROR" for l, _ in issues) else 0


if __name__ == "__main__":
    sys.exit(main())
