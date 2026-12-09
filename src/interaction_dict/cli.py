"""命令行入口。

用法：
  python -m interaction_dict.cli docs            生成 docs/ 下三份 Markdown 交付文档
  python -m interaction_dict.cli summary         打印两张字典与口径的摘要
  python -m interaction_dict.cli check           校验字典数据（硬约束自检，退出码非 0 表示不达标）
  python -m interaction_dict.cli examples        回放口径里的虚构判定例子，核对判定引擎结论
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .docs import generate_docs
from .engine import judge
from .loader import load_channels, load_interaction_types, load_policy


def _cmd_docs(args: argparse.Namespace) -> int:
    target = Path(args.target)
    written = generate_docs(target)
    for path in written:
        print("written " + str(path))
    return 0


def _cmd_summary(args: argparse.Namespace) -> int:
    type_doc, _ = load_interaction_types()
    channel_doc, _ = load_channels()
    policy = load_policy()
    payload = {
        "interaction_types": {
            "version": type_doc.version,
            "total": len(type_doc.items),
            "effective": sum(1 for i in type_doc.items if i.counts_as_effective),
            "items": [
                {
                    "code": i.code,
                    "name": i.name,
                    "counts_as_effective": i.counts_as_effective,
                    "weight": str(i.weight),
                }
                for i in type_doc.items
            ],
        },
        "channels": {
            "version": channel_doc.version,
            "total": len(channel_doc.items),
            "effective": sum(1 for i in channel_doc.items if i.counts_as_effective),
            "items": [
                {
                    "code": i.code,
                    "name": i.name,
                    "counts_as_effective": i.counts_as_effective,
                    "weight": str(i.weight),
                    "channel_group": i.channel_group,
                }
                for i in channel_doc.items
            ],
        },
        "policy": {
            "version": policy.version,
            "rules": len(policy.rules),
            "examples": len(policy.examples),
        },
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    """硬约束自检：每条都有 counts_as_effective 与 weight；渠道数 >= 7；口径有段落与 >= 2 个例子。"""
    problems: list[str] = []
    type_doc, type_index = load_interaction_types()
    channel_doc, channel_index = load_channels()
    policy = load_policy()

    for doc in (type_doc, channel_doc):
        for item in doc.items:
            if item.counts_as_effective is None:
                problems.append(doc.dictionary + "/" + item.code + " 缺少 counts_as_effective")
            if item.weight is None:
                problems.append(doc.dictionary + "/" + item.code + " 缺少 weight")
            if not item.description.strip():
                problems.append(doc.dictionary + "/" + item.code + " 缺少说明")
    if len(channel_doc.items) < 7:
        problems.append("沟通渠道不足 7 种（当前 " + str(len(channel_doc.items)) + " 种）")
    if not policy.statement.strip():
        problems.append("有效互动口径缺少一段话说明")
    if len(policy.examples) < 2:
        problems.append("有效互动例子少于 2 个（当前 " + str(len(policy.examples)) + " 个）")

    for example in policy.examples:
        if example.interaction_type_code not in type_index:
            problems.append(example.example_id + " 引用了未知互动类型 " + example.interaction_type_code)
        if example.channel_code not in channel_index:
            problems.append(example.example_id + " 引用了未知沟通渠道 " + example.channel_code)

    print(
        "互动类型 " + str(len(type_doc.items)) + " 条；沟通渠道 " + str(len(channel_doc.items))
        + " 条；口径规则 " + str(len(policy.rules)) + " 条；判定例子 " + str(len(policy.examples)) + " 个"
    )
    if problems:
        print("不达标项:")
        for problem in problems:
            print("  - " + problem)
        return 1
    print("全部硬约束通过")
    return 0


def _cmd_examples(args: argparse.Namespace) -> int:
    """回放口径里的虚构判定例子，核对判定引擎结论与预期是否一致。"""
    policy = load_policy()
    failures = 0
    for example in policy.examples:
        result = judge(example.record)
        ok = result.effective == example.expected_effective and result.weight == example.expected_weight
        status = "OK" if ok else "MISMATCH"
        if not ok:
            failures += 1
        print(
            "[" + status + "] " + example.example_id + " " + example.title + ": "
            + "effective=" + str(result.effective) + " weight=" + str(result.weight)
            + " rules=" + ",".join(result.applied_rules)
        )
        if not ok:
            print("    预期 effective=" + str(example.expected_effective) + " weight=" + str(example.expected_weight))
            print("    实际 " + result.reason)
    print("共 " + str(len(policy.examples)) + " 个例子，不一致 " + str(failures) + " 个")
    return 1 if failures else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="interaction_dict", description="互动类型与沟通渠道字典工具")
    sub = parser.add_subparsers(dest="command", required=True)

    p_docs = sub.add_parser("docs", help="生成 Markdown 交付文档")
    p_docs.add_argument("--target", default="docs", help="输出目录（默认 docs）")
    p_docs.set_defaults(func=_cmd_docs)

    sub.add_parser("summary", help="打印字典摘要").set_defaults(func=_cmd_summary)
    sub.add_parser("check", help="校验字典硬约束").set_defaults(func=_cmd_check)
    sub.add_parser("examples", help="回放口径判定例子").set_defaults(func=_cmd_examples)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
