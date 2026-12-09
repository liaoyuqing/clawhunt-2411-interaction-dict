"""字典数据本身的硬约束测试（对应验收标准 1、2）。"""

from __future__ import annotations

import pytest

from interaction_dict.loader import (
    DictionaryError,
    get_channel,
    get_interaction_type,
    load_channels,
    load_interaction_types,
    load_policy,
)

REQUIRED_CHANNEL_NAMES = ["面谈", "电话", "企业微信", "个人微信", "邮件", "小程序消息", "活动现场"]


def test_interaction_types_load_and_have_required_fields():
    doc, index = load_interaction_types()
    assert doc.dictionary == "interaction_type"
    assert len(doc.items) >= 5
    for item in doc.items:
        assert isinstance(item.counts_as_effective, bool), item.code
        assert item.weight is not None, item.code
        assert item.weight >= 0
        assert item.description.strip(), item.code
        assert item.code in index


def test_every_interaction_type_declares_effective_flag_and_weight():
    doc, _ = load_interaction_types()
    for item in doc.items:
        assert item.counts_as_effective in (True, False)
        assert item.weight is not None


def test_channel_dictionary_has_at_least_seven_channels():
    doc, _ = load_channels()
    assert len(doc.items) >= 7


def test_channel_dictionary_contains_required_channel_names():
    doc, _ = load_channels()
    names = {item.name for item in doc.items}
    for required in REQUIRED_CHANNEL_NAMES:
        assert required in names, required


def test_every_channel_declares_effective_flag_and_weight():
    doc, _ = load_channels()
    for item in doc.items:
        assert isinstance(item.counts_as_effective, bool), item.code
        assert item.weight is not None
        assert item.weight >= 0


def test_required_channel_weights_present():
    """需求点名的 7 个渠道权重都有建议初值。"""
    expected = {
        "CH_FACE_TO_FACE": 3.0,
        "CH_PHONE": 2.0,
        "CH_WECOM": 1.5,
        "CH_WECHAT": 1.0,
        "CH_EMAIL": 1.0,
        "CH_MINI_PROGRAM": 0.5,
        "CH_EVENT_SITE": 1.5,
    }
    for code, weight in expected.items():
        assert float(get_channel(code).weight) == weight


def test_reference_weights_match_requirement_examples():
    """需求里给出的建议初值：面谈 3、电话 2、微信 1、系统事件 0.5。"""
    assert float(get_interaction_type("ITV_FACE_TO_FACE").weight) == 3.0
    assert float(get_interaction_type("ITV_PHONE_CALL").weight) == 2.0
    assert float(get_interaction_type("ITV_ONLINE_MESSAGE").weight) == 1.0
    assert float(get_interaction_type("ITV_SYSTEM_EVENT").weight) == 0.5


def test_codes_are_unique_and_stable_format():
    for loader in (load_interaction_types, load_channels):
        doc, _ = loader()
        codes = [item.code for item in doc.items]
        assert len(codes) == len(set(codes))
        for code in codes:
            assert code.isupper()
            assert "_" in code


def test_unknown_code_raises_dictionary_error():
    with pytest.raises(DictionaryError):
        get_interaction_type("ITV_NOT_EXIST")
    with pytest.raises(DictionaryError):
        get_channel("CH_NOT_EXIST")


def test_missing_effective_flag_is_rejected_by_schema():
    """反向对照：抽掉 counts_as_effective 必须校验失败，证明该字段是硬约束。"""
    from pydantic import ValidationError

    from interaction_dict.models import DictionaryItem

    with pytest.raises(ValidationError):
        DictionaryItem(code="ITV_X", name="缺少标记的条目", weight=1.0, description="x", sort_order=1)


def test_missing_weight_is_rejected_by_schema():
    from pydantic import ValidationError

    from interaction_dict.models import DictionaryItem

    with pytest.raises(ValidationError):
        DictionaryItem(
            code="ITV_X",
            name="缺少权重的条目",
            counts_as_effective=True,
            description="x",
            sort_order=1,
        )
