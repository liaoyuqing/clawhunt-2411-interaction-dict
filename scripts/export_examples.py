"""把 4 个虚构判定例子导出成 JSON，供小程序会员端 / 工作台前端直接渲染。

用法（在工程根目录）：
    $env:PYTHONPATH = "src"
    .\.venv\\Scripts\\python.exe scripts\\export_examples.py

输出：src/interaction_dict/data/examples.json（按 example_id 排序，含中文事实与判定结论）。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from interaction_dict.formats import fmt_weight  # noqa: E402
from interaction_dict.loader import load_interaction_types, load_channels, load_policy  # noqa: E402


def main() -> int:
    type_index = {item.code: item for item in load_interaction_types()[0].items}
    channel_index = {item.code: item for item in load_channels()[0].items}
    policy = load_policy()
    payload = []
    for example in policy.examples:
        payload.append(
            {
                "example_id": example.example_id,
                "title": example.title,
                "background": example.background,
                "facts": example.facts,
                "interaction_type_code": example.interaction_type_code,
                "interaction_type_name": type_index[example.interaction_type_code].name,
                "channel_code": example.channel_code,
                "channel_name": channel_index[example.channel_code].name,
                "expected_effective": example.expected_effective,
                "expected_weight": fmt_weight(example.expected_weight),
                "expected_reason": example.expected_reason,
            }
        )
    out = ROOT / "src" / "interaction_dict" / "data" / "examples.json"
    out.write_text(json.dumps({"policy": policy.policy, "version": policy.version, "examples": payload}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"written {out.relative_to(ROOT)} ({len(payload)} examples)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())