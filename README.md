# cn-content-loop

**一个给中文内容运营用的 Agent Skill：把「写 → 发 → 复盘」变成有判定标准的流程。**

不是文案生成器。它做三件文案工具不做的事：

1. **发布前体检**——字数、标签、极限词、站外导流、结构，一次跑完，出错就拦住你。
2. **一稿多平台**——小红书 / 公众号 / 视频号 / 朋友圈的规则不同，别再复制粘贴。
3. **复盘给结论**——贴进后台 CSV，输出四象限诊断和「下一篇只改一个变量」。

## 30 秒上手

```bash
git clone https://github.com/gf1270/skills-1
cd skills-1

# 1. 体检一篇小红书草稿
python3 scripts/check_post.py --platform xhs --file examples/demo-xhs.md

# 2. 看它怎么拦下一篇（故意写坏的）
python3 scripts/check_post.py --platform xhs --file examples/demo-bad.md

# 3. 用示例数据跑一次复盘
python3 scripts/review.py --demo
```

真实输出（好稿通过）：

```
平台：小红书（标题≤20 · 正文≤1000 · 标签 3-10）
字数：标题 8 · 正文 226 · 标签 4
结果：ERROR 0 / WARN 0

[OK] 全部通过，可以发。
```

真实输出（坏稿被拦，退出码 1）：

```
结果：ERROR 2 / WARN 5

[ERROR] 效果承诺 / 医疗金融承诺：7天瘦、不反弹、根治、立竿见影（删掉重写）
[ERROR] 站外导流高风险词：加微信（会被限流）
[WARN] 话题标签 1 个，建议至少 3 个
[WARN] 疑似广告法绝对化用语：全网第一、绝对（商业内容必须改写）
[WARN] 段落少于 3 段：手机上会是一大坨字，读者划走

=> 有 ERROR，改完再发。
```

复盘输出（节选）：

```
| # | 标题 | 曝光 | 阅读 | 点击率 | 互动率 | 涨粉率 | 诊断 |
| 1 | 为什么你越努力越穷 | 60000 | 9000 | 15.0% | 9.3% | 0.10% | 缺关注理由 |
| 4 | 通勤包里我只留这7样 | 50000 | 3000 | 6.0% | 8.0% | 0.50% | 标题/封面拖后腿 |

### 下一篇只改一个变量
把《通勤包里我只留这7样》的标题按它的钩子重写一版，正文、配图、发布时间全部不动。
预期：点击率从 6.0% 提到 10.1% 以上。
```

## 它不做什么（重要）

**小红书和公众号没有面向个人的开放发布接口。** 任何「一键发布」工具都是模拟点击，有封号风险。
所以本 skill 的「发」= 交付**可直接粘贴的成品 + 发布检查清单**；只有群通知是真发送：

```bash
FEISHU_WEBHOOK=https://open.feishu.cn/open-apis/bot/v2/hook/xxx \
  python3 scripts/push_draft.py --target feishu --file draft.md
```

支持飞书 / 钉钉 / 企微群机器人，`--dry-run` 可先看 payload。

## 装到你的 Agent

| 方式 | 命令 |
|---|---|
| Agent Skills 标准 | `npx skills add gf1270/skills-1` |
| Claude Code | `git clone https://github.com/gf1270/skills-1 ~/.claude/skills/cn-content-loop` |
| Cursor / Codex / Copilot / Trae | 把整个文件夹放进对应的 skills 目录 |
| 任意 Agent | 直接把 `SKILL.md` 的内容粘进 system prompt |

## 目录结构

```
SKILL.md                     # 主流程（写入即用）
references/
  platform-specs.md          # 各平台字数/结构/审核雷区 + 发布清单
  hook-patterns.md           # 12 种开头钩子（含反例）
  ad-law-words.md            # 极限词 / 行业禁用表述 / 替代写法
  review-playbook.md         # 指标口径、基准、四象限、实验设计
scripts/
  check_post.py              # 发布前体检
  push_draft.py              # 推送草稿到群
  review.py                  # 数据复盘
  validate_skill.py          # 校验 SKILL.md（CI 用）
examples/
  demo-xhs.md                # 能通过的好稿
  demo-bad.md                # 会被拦的坏稿
```

## 设计原则

- **给判定标准，不给感觉**：「前 2 行 ≤ 60 字」比「开头要有吸引力」有用
- **能跑脚本就不靠自觉**：体检是命令，不是建议
- **诚实边界**：不能自动发就是不能，不用「自动化」包装
- **反例比正例重要**：每个参考文件都写「这样是错的」

## Roadmap

- [ ] `--config` 读本地基准值，替换经验默认值
- [ ] 从「创作中心」导出 CSV 的字段适配（小红书 / 公众号后台导出格式）
- [ ] 系列内容管理：同一选题的第 2、3 篇自动衔接
- [ ] 「封面文案」检查（首图上的字也算标题）

## License

MIT。参考文件里的平台规格是经验值，不构成合规承诺——发布前请自行核对平台最新规则。
