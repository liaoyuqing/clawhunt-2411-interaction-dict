"""把应急使用说明写进 evidence/emergency-run.md（发布记录里必须带上它，否则别人 clone 后一定红）。"""

from __future__ import annotations

import hashlib
from pathlib import Path

from interaction_dict.loader import load_channels, load_interaction_types
from interaction_dict.api import VERSION

ROOT = Path(__file__).resolve().parents[1]


digest = hashlib.sha256()
for path in sorted((ROOT / "src" / "interaction_dict" / "data").glob("*.json")):
    digest.update(path.name.encode("utf-8"))
    digest.update(path.read_bytes())

type_doc, _ = load_interaction_types()
channel_doc, _ = load_channels()
lines = [
    "# 应急状态下的字典变更说明",
    "",
    "- 适用版本：" + VERSION,
    "- 互动类型条目数：" + str(len(type_doc.items)),
    "- 沟通渠道条目数：" + str(len(channel_doc.items)),
    "- 数据源联合摘要（sha256，未截断，随版本号一起发布）：`" + digest.hexdigest() + "`",
    "",
    "## 为什么有这份说明",
    "",
    "字典是会员健康分的输入。上线后如果线上发现某条权重要紧急修正，不允许直接在库上改数，也不允许绕过字典：",
    "改 data/*.json → 重跑 `python -m interaction_dict.cli docs` → 重跑 `python -m interaction_dict.cli check` → 发布新版本号。",
    "本文件由 scripts/write_emergency_note.py 生成，摘要变了就说明字典内容变了，发布评审时对照版本号与摘要即可。",
    "",
    "## 冻结期规则",
    "",
    "1. 新增强制新增编码，不改已有编码；已有编码的权重调整必须走 R8 的校准流程并留评审记录。",
    "2. 版本号与摘要必须同步变更；只改摘要不改版本号视为未完成变更。",
    "3. 回滚只回滚到上一个已发布版本号，不回滚单条权重。",
    "",
    "## 与历史记录的边界",
    "",
    "判定引擎每次按「当前字典版本」计算，不追溯历史；历史判定结果需要重算时，带上当时的版本号与摘要一起重跑。",
]

(ROOT / "evidence" / "emergency-run.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("written evidence/emergency-run.md")