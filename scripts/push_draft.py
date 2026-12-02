#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把草稿推到飞书 / 钉钉 / 企微群，供团队评审。

用法::

    export FEISHU_WEBHOOK="https://open.feishu.cn/open-apis/bot/v2/hook/xxx"
    python3 scripts/push_draft.py --target feishu --file draft.md

    python3 scripts/push_draft.py --target dingtalk --file draft.md --dry-run

安全设置（群机器人后台）：飞书用「自定义关键词」；钉钉用「关键词」或「加签」；
企微用「Webhook 地址」即可。关键词请选草稿里必然出现的词，例如「草稿」。

只在本地执行，不经过任何第三方服务。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request

if sys.platform == "win32":  # 让 cmd / conhost 正确显示中文
    try:
        import ctypes

        ctypes.windll.kernel32.SetConsoleOutputCP(65001)
    except Exception:  # noqa: BLE001
        pass

ENV = {
    "feishu": "FEISHU_WEBHOOK",
    "dingtalk": "DINGTALK_WEBHOOK",
    "wecom": "WECOM_WEBHOOK",
}
LIMIT = 3500  # 各平台单条消息上限不同，统一截断到 3500 字符最稳


def build_payload(target: str, text: str) -> dict:
    text = text[:LIMIT]
    if target == "feishu":
        return {"msg_type": "text", "content": {"text": text}}
    if target == "dingtalk":
        return {"msgtype": "markdown", "markdown": {"title": "内容草稿", "text": text}}
    return {"msgtype": "markdown", "markdown": {"content": text}}


def send(url: str, payload: dict) -> tuple[int, str]:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json; charset=utf-8"}
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status, resp.read().decode("utf-8", "replace")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="把草稿推到群里")
    ap.add_argument("--target", required=True, choices=sorted(ENV))
    ap.add_argument("--file", required=True)
    ap.add_argument("--dry-run", action="store_true", help="只打印，不发送")
    args = ap.parse_args(argv)

    text = open(args.file, encoding="utf-8-sig").read().strip()
    if not text:
        print("[ERROR] 文件是空的")
        return 1

    payload = build_payload(args.target, text)
    if args.dry_run:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    var = ENV[args.target]
    url = os.environ.get(var, "").strip()
    if not url:
        print(f"[ERROR] 没设置环境变量 {var}")
        return 1

    try:
        status, body = send(url, payload)
    except Exception as exc:  # noqa: BLE001 - 网络错误统一提示
        print(f"[ERROR] 发送失败：{exc}")
        return 1

    ok = status == 200 and '"code":0' in body.replace(" ", "") or '"errcode":0' in body.replace(" ", "")
    print(f"[{'OK' if ok else 'WARN'}] HTTP {status} · {body[:200]}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
