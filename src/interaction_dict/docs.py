"""从唯一数据源生成 Markdown 交付文档。

生成的文档（docs/ 下）：
- interaction-type-dictionary.md：互动类型字典
- channel-dictionary.md：沟通渠道字典
- effective-interaction-policy.md：有效互动口径说明（含虚构判定例子）

文档与 JSON 数据同源，改 JSON 后重跑 python -m interaction_dict.cli docs 即可重新生成，
不会出现「文档写了 7 个渠道、字典里是 8 个」这类漂移。
"""

from __future__ import annotations

from pathlib import Path

from .formats import fmt_decimal, fmt_weight
from .loader import load_channels, load_interaction_types, load_policy
from .models import Dictionary

BT = chr(96)


def _bool_cn(value: bool) -> str:
    return "是" if value else "否"


def _code(value: str) -> str:
    return BT + value + BT


def _condition_text(item: object) -> str:
    """把判定条件开关翻译成中文，便于业务方直接读表。"""
    parts: list[str] = []
    if getattr(item, "requires_counterpart_response", False):
        parts.append("需对方回应")
    if getattr(item, "requires_both_confirmation", False):
        parts.append("需供需双方确认")
    if not getattr(item, "counts_as_effective", True):
        return "不计入"
    return "、".join(parts) if parts else "无附加条件"


def render_dictionary(dict_doc: Dictionary) -> str:
    lines: list[str] = []
    lines.append("# " + dict_doc.title)
    lines.append("")
    lines.append("- 字典标识：" + _code(dict_doc.dictionary))
    lines.append("- 版本：" + dict_doc.version + "（更新日期 " + dict_doc.updated_at + "）")
    lines.append("- 条目数：" + str(len(dict_doc.items)))
    lines.append("- 说明：" + dict_doc.note)
    lines.append("")
    is_type_doc = dict_doc.dictionary == "interaction_type"
    if is_type_doc:
        lines.append("| 编码 | 名称 | 计入有效互动 | 权重 | 记录来源 | 计入条件 | 说明 |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    else:
        lines.append("| 编码 | 名称 | 计入有效互动 | 权重 | 渠道分组 | 说明 |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
    for item in dict_doc.items:
        row = "| " + item.code + " | " + item.name + " | " + _bool_cn(item.counts_as_effective)
        row += " | " + fmt_weight(item.weight) + " |"
        if is_type_doc:
            row += (item.record_scope or "-") + " | " + _condition_text(item) + " | "
        else:
            row += (item.channel_group or "-") + " | "
        row += item.description + " |"
        lines.append(row)
    lines.append("")
    return "\n".join(lines)


def render_policy() -> str:
    policy = load_policy()
    lines: list[str] = []
    lines.append("# 有效互动口径说明")
    lines.append("")
    lines.append("- 口径标识：" + _code(policy.policy))
    lines.append("- 版本：" + policy.version + "（更新日期 " + policy.updated_at + "）")
    lines.append("")
    lines.append("## 口径（一段话）")
    lines.append("")
    lines.append(policy.statement)
    lines.append("")
    lines.append("## 规则表")
    lines.append("")
    for rule in policy.rules:
        lines.append("- " + rule)
    lines.append("")
    lines.append("## 判定例子（均为虚构数据）")
    lines.append("")
    for example in policy.examples:
        lines.append("### " + example.example_id + " " + example.title)
        lines.append("")
        lines.append("- 场景：" + example.background)
        lines.append(
            "- 互动类型：" + _code(example.interaction_type_code)
            + "　沟通渠道：" + _code(example.channel_code)
        )
        lines.append("- 事实：")
        for fact in example.facts:
            lines.append("  - " + fact)
        lines.append("- 判定结果：" + ("计入有效互动" if example.expected_effective else "不计入有效互动"))
        lines.append("- 有效互动权重：" + fmt_weight(example.expected_weight))
        lines.append("- 判定理由：" + example.expected_reason)
        lines.append("")
    return "\n".join(lines)


def generate_docs(target_dir: Path) -> list[Path]:
    """生成三份文档，返回生成的文件路径列表。"""
    target_dir.mkdir(parents=True, exist_ok=True)
    type_doc, _ = load_interaction_types()
    channel_doc, _ = load_channels()
    written: list[Path] = []
    for name, content in (
        ("interaction-type-dictionary.md", render_dictionary(type_doc)),
        ("channel-dictionary.md", render_dictionary(channel_doc)),
        ("effective-interaction-policy.md", render_policy()),
    ):
        path = target_dir / name
        # newline 固定为 LF：统一以 LF 写盘，避免 Windows 上变成 CRLF 后与文档内容比对失败
        path.write_text(content, encoding="utf-8", newline="\n")
        written.append(path)
    return written
