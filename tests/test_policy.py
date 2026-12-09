"""有效互动口径与判定引擎测试（对应验收标准 3）。"""

from __future__ import annotations

from decimal import Decimal

from interaction_dict.engine import judge, score_interactions
from interaction_dict.loader import load_policy
from interaction_dict.models import InteractionRecord


def test_policy_has_one_paragraph_statement_and_at_least_two_examples():
    policy = load_policy()
    assert len(policy.statement.strip()) > 80
    assert len(policy.examples) >= 2
    assert len(policy.rules) >= 5


def test_policy_examples_are_fictional_and_have_expected_results():
    policy = load_policy()
    for example in policy.examples:
        assert example.background.strip()
        assert len(example.facts) >= 1
        result = judge(example.record)
        assert result.effective is example.expected_effective, example.example_id
        assert result.weight == example.expected_weight, example.example_id


def test_all_policy_examples_replay_without_mismatch():
    policy = load_policy()
    for example in policy.examples:
        result = judge(example.record)
        assert result.effective == example.expected_effective, example.example_id
        assert result.weight == example.expected_weight, example.example_id
        assert result.applied_rules, example.example_id


def test_no_contact_attempt_is_not_effective():
    record = InteractionRecord(
        interaction_type_code="ITV_NO_CONTACT",
        channel_code="CH_PHONE",
        counterpart_responded=False,
        substantive=False,
    )
    result = judge(record)
    assert result.effective is False
    assert result.weight == Decimal("0")
    assert "R1" in result.applied_rules


def test_system_event_is_not_effective():
    record = InteractionRecord(
        interaction_type_code="ITV_SYSTEM_EVENT",
        channel_code="CH_MINI_PROGRAM",
        system_generated=True,
        substantive=False,
    )
    result = judge(record)
    assert result.effective is False
    assert "R1" in result.applied_rules
    assert "R2" in result.applied_rules


def test_face_to_face_with_response_is_effective():
    record = InteractionRecord(
        interaction_type_code="ITV_FACE_TO_FACE",
        channel_code="CH_FACE_TO_FACE",
        counterpart_responded=True,
        substantive=True,
    )
    result = judge(record)
    assert result.effective is True
    assert result.weight == Decimal("3.0")
    assert "R6" in result.applied_rules


def test_email_without_reply_is_not_effective():
    record = InteractionRecord(
        interaction_type_code="ITV_EMAIL",
        channel_code="CH_EMAIL",
        counterpart_responded=False,
        substantive=True,
    )
    result = judge(record)
    assert result.effective is False
    assert "R4" in result.applied_rules


def test_resource_intro_requires_both_sides_confirmation():
    record = InteractionRecord(
        interaction_type_code="ITV_RESOURCE_INTRO",
        channel_code="CH_EMAIL",
        counterpart_responded=True,
        both_sides_confirmed=False,
        substantive=True,
    )
    result = judge(record)
    assert result.effective is False
    assert "R5" in result.applied_rules


def test_channel_does_not_change_effectiveness():
    """反向对照：同一条事实换成不同渠道，有效性判定不变。"""
    base = dict(counterpart_responded=True, substantive=True)
    face = judge(
        InteractionRecord(interaction_type_code="ITV_ONLINE_MESSAGE", channel_code="CH_WECOM", **base)
    )
    wechat = judge(
        InteractionRecord(interaction_type_code="ITV_ONLINE_MESSAGE", channel_code="CH_WECHAT", **base)
    )
    assert face.effective is wechat.effective is True
    assert face.weight == wechat.weight == Decimal("1.0")


def test_system_generated_overrides_effective_type():
    record = InteractionRecord(
        interaction_type_code="ITV_ONLINE_MESSAGE",
        channel_code="CH_WECOM",
        counterpart_responded=True,
        system_generated=True,
    )
    result = judge(record)
    assert result.effective is False
    assert "R2" in result.applied_rules


def test_no_substantive_content_blocks_effectiveness():
    record = InteractionRecord(
        interaction_type_code="ITV_ONLINE_MESSAGE",
        channel_code="CH_WECOM",
        counterpart_responded=True,
        substantive=False,
    )
    result = judge(record)
    assert result.effective is False
    assert "R3" in result.applied_rules


def test_score_interactions_sums_weights():
    records = [
        InteractionRecord(
            interaction_type_code="ITV_FACE_TO_FACE",
            channel_code="CH_FACE_TO_FACE",
            counterpart_responded=True,
        ),
        InteractionRecord(
            interaction_type_code="ITV_ONLINE_MESSAGE",
            channel_code="CH_WECOM",
            counterpart_responded=True,
        ),
        InteractionRecord(
            interaction_type_code="ITV_SYSTEM_EVENT",
            channel_code="CH_MINI_PROGRAM",
            system_generated=True,
        ),
    ]
    score = score_interactions(records)
    assert score.total_records == 3
    assert score.effective_records == 2
    assert score.effective_weight_sum == Decimal("4.0")
    assert score.reference_weight_sum == Decimal("0.5")
    assert score.average_effective_weight == Decimal("2.00")
    assert score.effective_by_type["ITV_FACE_TO_FACE"] == 1
    assert score.effective_by_channel["CH_WECOM"] == 1


def test_score_of_empty_list_is_zero():
    score = score_interactions([])
    assert score.total_records == 0
    assert score.effective_records == 0
    assert score.effective_weight_sum == Decimal("0")
    assert score.average_effective_weight == Decimal("0")
