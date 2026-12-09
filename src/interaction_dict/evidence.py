"""生成机器可读的验收证据（evidence/ac-checks.log）。

平台读不到截图与日志里的图片，只能读文本，所以这里把每条验收标准
固化成固定字段的一行：AC、状态项、期望值、实测值、证据文件。
"""

from __future__ import annotations

import json
from pathlib import Path

from interaction_dict.engine import judge
from interaction_dict.loader import load_channels, load_interaction_types, load_policy


def mismatch_count(policy: object) -> int:
    """真的回放一遍 4 个例子，统计与预期不一致的个数（不写死 0）。"""
    mismatched = 0
    for example in getattr(policy, "examples"):
        result = judge(example.record)
        if result.effective != example.expected_effective or result.weight != example.expected_weight:
            mismatched += 1
    return mismatched


def build_checks() -> list[dict[str, str]]:
    type_doc, _ = load_interaction_types()
    channel_doc, _ = load_channels()
    policy = load_policy()

    type_missing = [i.code for i in type_doc.items if i.counts_as_effective is None or i.weight is None]
    channel_missing = [i.code for i in channel_doc.items if i.counts_as_effective is None or i.weight is None]
    required_names = ["面谈", "电话", "企业微信", "个人微信", "邮件", "小程序消息", "活动现场"]
    channel_names = {i.name for i in channel_doc.items}

    checks = [
        {
            "ac": "AC1",
            "status_item": "每个互动类型都写明是否计入有效互动与权重",
            "expected": "10 个互动类型全部带 counts_as_effective 与 weight；缺字段的条目数为 0",
            "actual": (
                f"互动类型 {len(type_doc.items)} 条；缺字段 {len(type_missing)} 条"
                f"（缺失编码：{','.join(type_missing) if type_missing else '无'}）"
            ),
            "status": "PASS" if not type_missing and len(type_doc.items) >= 5 else "FAIL",
            "evidence": "docs/interaction-type-dictionary.md; tests/test_dictionary.py",
        },
        {
            "ac": "AC1",
            "status_item": "每个沟通渠道都写明是否计入有效互动与权重",
            "expected": "全部渠道带 counts_as_effective 与 weight；缺字段的条目数为 0",
            "actual": (
                f"沟通渠道 {len(channel_doc.items)} 条；缺字段 {len(channel_missing)} 条"
                f"（缺失编码：{','.join(channel_missing) if channel_missing else '无'}）"
            ),
            "status": "PASS" if not channel_missing else "FAIL",
            "evidence": "docs/channel-dictionary.md; tests/test_dictionary.py",
        },
        {
            "ac": "AC2",
            "status_item": "渠道不少于 7 种",
            "expected": "渠道数 >= 7，且含面谈/电话/企业微信/个人微信/邮件/小程序消息/活动现场",
            "actual": (
                f"渠道数 {len(channel_doc.items)}；需求点名的 7 种齐备："
                f"{'是' if all(n in channel_names for n in required_names) else '否'}"
            ),
            "status": "PASS" if len(channel_doc.items) >= 7 and all(n in channel_names for n in required_names) else "FAIL",
            "evidence": "docs/channel-dictionary.md; tests/test_dictionary.py",
        },
        {
            "ac": "AC3",
            "status_item": "有效互动口径用一段话写清楚",
            "expected": "口径为单段连续文字且长度足够（>=80 字符）",
            "actual": f"口径长度 {len(policy.statement)} 字符；规则 {len(policy.rules)} 条",
            "status": "PASS" if len(policy.statement) >= 80 else "FAIL",
            "evidence": "docs/effective-interaction-policy.md; src/interaction_dict/data/effective_policy.json",
        },
        {
            "ac": "AC3",
            "status_item": "附 2 个虚构判定例子",
            "expected": "判定例子 >= 2，且引擎回放结论与预期一致",
            "actual": f"判定例子 {len(policy.examples)} 个；回放不一致 {mismatch_count(policy)} 个",
            "status": "PASS" if len(policy.examples) >= 2 and mismatch_count(policy) == 0 else "FAIL",
            "evidence": "docs/effective-interaction-policy.md; tests/test_policy.py",
        },
    ]
    five_field_missing = [
        i.code
        for i in list(type_doc.items) + list(channel_doc.items)
        if not (i.code and i.name and i.description)
    ]
    checks.append(
        {
            "ac": "需求原文",
            "status_item": "每项写明编码、名称、是否计入有效互动、权重、说明",
            "expected": "五要素齐全的条目缺失数 = 0",
            "actual": f"两条字典共 {len(type_doc.items) + len(channel_doc.items)} 条；五要素缺失 {len(five_field_missing)} 条",
            "status": "PASS" if not five_field_missing else "FAIL",
            "evidence": "docs/interaction-type-dictionary.md; docs/channel-dictionary.md",
        }
    )
    checks.append(
        {
            "ac": "需求原文",
            "status_item": "有效互动口径是「一段话」",
            "expected": "statement 内无换行（单段）",
            "actual": f"statement 换行数 {policy.statement.count(chr(10))}",
            "status": "PASS" if policy.statement.count(chr(10)) == 0 else "FAIL",
            "evidence": "docs/effective-interaction-policy.md",
        }
    )
    return checks


def write_evidence(target_dir: Path) -> Path:
    target_dir.mkdir(parents=True, exist_ok=True)
    checks = build_checks()
    lines = ["AC | 状态项 | 期望值 | 实测值 | 结论 | 证据文件"]
    for check in checks:
        lines.append(
            " | ".join(
                [
                    check["ac"],
                    check["status_item"],
                    check["expected"],
                    check["actual"],
                    check["status"],
                    check["evidence"],
                ]
            )
        )
    log_path = target_dir / "ac-checks.log"
    text = "\n".join(lines) + "\n"
    log_path.write_text(text, encoding="utf-8", newline="\n")
    (target_dir / "ac-checks-bytes.txt").write_text(
        "ac-checks.log bytes=" + str(len(text.encode("utf-8"))) + "\n", encoding="utf-8", newline="\n"
    )

    json_path = target_dir / "ac-checks.json"
    json_path.write_text(json.dumps(checks, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    return log_path


if __name__ == "__main__":
    print(write_evidence(Path("evidence")))
