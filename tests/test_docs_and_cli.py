"""文档生成与 CLI 自检测试。

保证「交付文档」与「字典数据」同源：改数据 → 重跑 docs → 文档跟着变，
不会出现文档写 7 个渠道、数据里是 8 个的漂移。
"""

from __future__ import annotations

import json
from pathlib import Path

from interaction_dict.cli import main
from interaction_dict.docs import generate_docs, render_dictionary, render_policy
from interaction_dict.loader import load_channels, load_interaction_types


def test_generate_docs_writes_three_files(tmp_path: Path):
    written = generate_docs(tmp_path)
    names = {p.name for p in written}
    assert names == {
        "interaction-type-dictionary.md",
        "channel-dictionary.md",
        "effective-interaction-policy.md",
    }
    for path in written:
        assert path.exists()
        assert path.stat().st_size > 0


def test_channel_doc_lists_every_channel():
    doc, _ = load_channels()
    rendered = render_dictionary(doc)
    for item in doc.items:
        assert item.code in rendered
        assert item.name in rendered


def test_interaction_type_doc_lists_effective_flag_and_weight():
    doc, _ = load_interaction_types()
    rendered = render_dictionary(doc)
    assert "计入有效互动" in rendered
    for item in doc.items:
        assert item.code in rendered
        assert str(item.weight) in rendered


def test_policy_doc_contains_statement_rules_and_examples():
    rendered = render_policy()
    assert "口径（一段话）" in rendered
    assert "判定例子（均为虚构数据）" in rendered
    assert rendered.count("### EX-") >= 2


def test_cli_check_exits_zero(capsys):
    assert main(["check"]) == 0
    captured = capsys.readouterr()
    assert "全部硬约束通过" in captured.out


def test_cli_examples_replay_matches(capsys):
    assert main(["examples"]) == 0
    captured = capsys.readouterr()
    assert "不一致 0 个" in captured.out


def test_cli_summary_outputs_json(capsys):
    assert main(["summary"]) == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["channels"]["total"] >= 7
    assert payload["policy"]["examples"] >= 2


def test_every_dictionary_entry_has_full_five_fields():
    """需求原文：每项写明编码、名称、是否计入有效互动、权重、说明。少一项即不合格。"""
    for loader in (load_interaction_types, load_channels):
        doc, _ = loader()
        for item in doc.items:
            assert item.code.strip(), item.code
            assert item.name.strip(), item.code
            assert isinstance(item.counts_as_effective, bool), item.code
            assert item.weight is not None, item.code
            assert len(item.description.strip()) >= 10, item.code


def test_policy_statement_is_single_paragraph():
    """口径必须是「一段话」：单段连续文字，不允许用换行拆成多条。"""
    from interaction_dict.loader import load_policy

    statement = load_policy().statement.strip()
    assert "\n" not in statement
    assert statement.startswith("有效互动口径")


def test_generated_docs_on_disk_match_current_data():
    """仓库里提交的 docs/ 必须与当前数据源一致，否则说明改数据忘了重新生成。"""
    root = Path(__file__).resolve().parents[1]
    expected_dir = root / "docs"
    type_doc, _ = load_interaction_types()
    channel_doc, _ = load_channels()
    assert (expected_dir / "interaction-type-dictionary.md").read_text(encoding="utf-8") == render_dictionary(type_doc)
    assert (expected_dir / "channel-dictionary.md").read_text(encoding="utf-8") == render_dictionary(channel_doc)
    assert (expected_dir / "effective-interaction-policy.md").read_text(encoding="utf-8") == render_policy()