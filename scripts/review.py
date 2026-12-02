#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""复盘：把后台导出的 CSV 变成三条结论 + 一个实验。

用法::

    python3 scripts/review.py --demo              # 生成示例数据并复盘
    python3 scripts/review.py --csv data.csv      # 复盘自己的数据

CSV 至少需要：曝光、阅读（观看/播放）、赞、收藏、评论。
列名中英文皆可，见 ALIASES；缺的列按 0 处理。

输出：指标表 + 每篇诊断 + 三条结论 + 下一篇只改一个变量的建议。
"""
from __future__ import annotations

import argparse
import csv
import io
import sys

if sys.platform == "win32":  # 让 cmd / conhost 正确显示中文
    try:
        import ctypes

        ctypes.windll.kernel32.SetConsoleOutputCP(65001)
    except Exception:  # noqa: BLE001
        pass

ALIASES = {
    "date": ["date", "日期", "时间", "发布时间"],
    "platform": ["platform", "平台"],
    "title": ["title", "标题", "笔记", "文章"],
    "impressions": ["impressions", "曝光", "曝光量", "展现", "展现量"],
    "views": ["views", "reads", "阅读", "阅读量", "观看", "播放", "播放量"],
    "likes": ["likes", "赞", "点赞", "点赞数"],
    "collects": ["collects", "收藏", "收藏数"],
    "comments": ["comments", "评论", "评论数"],
    "shares": ["shares", "转发", "分享", "分享数"],
    "follows": ["follows", "涨粉", "新增关注", "关注数"],
}

# 基准值为经验区间，用自己账号的历史中位数替换会更准。
BENCH = {
    "xhs": dict(ctr=0.10, eng=0.05, follow=0.005),
    "wechat": dict(ctr=0.05, eng=0.02, follow=0.002),
    "shipinhao": dict(ctr=0.08, eng=0.03, follow=0.003),
    "moments": dict(ctr=0.00, eng=0.03, follow=0.003),
    "default": dict(ctr=0.08, eng=0.04, follow=0.004),
}

# CSV 里写中文平台名也能对上基准值
PLATFORM_ALIAS = {
    "小红书": "xhs", "xhs": "xhs", "red": "xhs",
    "公众号": "wechat", "微信": "wechat", "wechat": "wechat",
    "视频号": "shipinhao", "shipinhao": "shipinhao",
    "朋友圈": "moments", "moments": "moments",
}


def bench_for(platform: str) -> dict:
    return BENCH.get(PLATFORM_ALIAS.get(platform.strip().lower(), ""), BENCH["default"])

DEMO_CSV = """日期,平台,标题,曝光,阅读,赞,收藏,评论,转发,涨粉
2026-11-20,小红书,通勤包里我只留这7样,50000,3000,120,80,30,10,15
2026-11-22,小红书,3天便当清单（附采购表）,40000,5600,60,30,10,8,22
2026-11-24,小红书,周三晚上8点的厨房,30000,3600,90,80,25,20,36
2026-11-26,小红书,为什么你越努力越穷,60000,9000,400,300,80,60,9
2026-11-28,公众号,我把工位改成了这样,9000,300,2,1,0,0,1
"""


def _norm(name: str) -> str:
    return name.strip().lstrip("\ufeff").lower().replace(" ", "")


def _as_int(v: str) -> int:
    v = (v or "").strip().replace(",", "").replace("%", "")
    if not v:
        return 0
    try:
        return int(float(v))
    except ValueError:
        return 0


def load_rows(text: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise SystemExit("CSV 没有表头")
    header = {_norm(h): h for h in reader.fieldnames}
    col: dict[str, str] = {}
    for key, names in ALIASES.items():
        for n in names:
            if _norm(n) in header:
                col[key] = header[_norm(n)]
                break

    for need in ("impressions", "views"):
        if need not in col:
            raise SystemExit(f"缺少必要列：{need}（可用列名：{ALIASES[need]}）")

    rows = []
    for r in reader:
        row = {k: (r.get(col[k], "") if k in col else "") for k in ALIASES}
        rows.append({
            "date": row["date"].strip(),
            "platform": row["platform"].strip() or "default",
            "title": row["title"].strip() or "(无标题)",
            "impressions": _as_int(row["impressions"]),
            "views": _as_int(row["views"]),
            "likes": _as_int(row["likes"]),
            "collects": _as_int(row["collects"]),
            "comments": _as_int(row["comments"]),
            "shares": _as_int(row["shares"]),
            "follows": _as_int(row["follows"]),
        })
    return rows


def diagnose(ctr: float, eng: float, fol: float, b: dict) -> tuple[str, str]:
    if ctr < 0.7 * b["ctr"] and eng >= b["eng"]:
        return "标题/封面拖后腿", "内容能留住人，问题在点击。只改标题与首图，正文别动。"
    if ctr >= 0.7 * b["ctr"] and eng < 0.7 * b["eng"]:
        return "内容留存差", "被点进来了但没互动。检查前 3 行、信息密度、结尾 CTA。"
    if ctr < 0.7 * b["ctr"] and eng < 0.7 * b["eng"]:
        return "选题或账号权重问题", "先换选题（换人群/换痛点），不要只改文案。"
    if fol < 0.5 * b["follow"]:
        return "缺关注理由", "数据和互动都正常却不涨粉。补一句「关注我能持续得到什么」。"
    return "健康", "维持结构，做单变量实验放大。"


def analyse(rows: list[dict]) -> str:
    for r in rows:
        r["ctr"] = r["views"] / r["impressions"] if r["impressions"] else 0.0
        r["eng"] = (r["likes"] + r["collects"] + r["comments"] + r["shares"]) / r["views"] if r["views"] else 0.0
        r["fol"] = r["follows"] / r["views"] if r["views"] else 0.0
        b = bench_for(r["platform"])
        r["diag"], r["advice"] = diagnose(r["ctr"], r["eng"], r["fol"], b)

    rows_sorted = sorted(rows, key=lambda x: x["views"], reverse=True)
    out = ["| # | 标题 | 曝光 | 阅读 | 点击率 | 互动率 | 涨粉率 | 诊断 |", "|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows_sorted, 1):
        out.append(
            f"| {i} | {r['title'][:18]} | {r['impressions']} | {r['views']} | "
            f"{r['ctr']:.1%} | {r['eng']:.1%} | {r['fol']:.2%} | {r['diag']} |"
        )

    if not rows:
        return "\n".join(out)

    avg_ctr = sum(r["ctr"] for r in rows) / len(rows)
    avg_eng = sum(r["eng"] for r in rows) / len(rows)
    avg_fol = sum(r["fol"] for r in rows) / len(rows)
    issues = [r for r in rows_sorted if r["diag"] != "健康"]

    out.append("")
    out.append(f"平均：点击率 {avg_ctr:.1%} · 互动率 {avg_eng:.1%} · 涨粉率 {avg_fol:.2%}")
    out.append("")
    out.append("### 三条结论")
    n = 0
    for r in issues:
        if n >= 3:
            break
        n += 1
        out.append(f"{n}. 《{r['title'][:20]}》—— {r['diag']}：{r['advice']}")
    if n == 0:
        out.append("1. 全部健康，说明选题与结构都对了，可以放大产能。")
        n = 1
    fallbacks = [
        f"样本只有 {len(rows)} 篇，先把基准换成自己账号的历史中位数，结论才站得住。",
        "缺「发布时段」维度：同一篇内容不同时段发，差异常常比文案本身还大。",
        "缺「封面版本」记录：想做 A/B，就得让每条只改一个变量。",
    ]
    for msg in fallbacks:
        if n >= 3:
            break
        n += 1
        out.append(f"{n}. {msg}")

    tune = max(rows, key=lambda x: x["eng"])
    same = [r for r in rows if r["platform"] == tune["platform"] and r is not tune]
    target = min(same, key=lambda x: x["ctr"]) if same else min(rows, key=lambda x: x["ctr"])
    out.append("")
    out.append("### 下一篇只改一个变量")
    out.append(
        f"对标《{tune['title'][:18]}》（互动率 {tune['eng']:.1%}，最高）。"
        f"把《{target['title'][:18]}》的**标题**按它的钩子重写一版，正文、配图、发布时间全部不动。"
    )
    out.append(f"预期：点击率从 {target['ctr']:.1%} 提到 {avg_ctr:.1%} 以上。")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="中文内容复盘")
    ap.add_argument("--csv", help="CSV 路径")
    ap.add_argument("--demo", action="store_true", help="用示例数据演示")
    ap.add_argument("--out", help="把报告写成 UTF-8 文件（避免 Windows 控制台乱码）")
    args = ap.parse_args(argv)

    if args.demo:
        text = DEMO_CSV
    elif args.csv:
        text = open(args.csv, encoding="utf-8-sig").read()
    else:
        ap.error("需要 --csv 或 --demo")

    report = analyse(load_rows(text))
    if args.out:
        from pathlib import Path

        Path(args.out).write_text(report + "\n", encoding="utf-8")
        print(f"[OK] 已写入 {args.out}")
    else:
        print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
