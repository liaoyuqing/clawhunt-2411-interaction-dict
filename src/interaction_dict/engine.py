"""有效互动判定与互动健康分计算。

口径（与 docs/effective-interaction-policy.md 一一对应，policy.statement 是同一段话）：
一次互动记录计入「有效互动」当且仅当：
  (1) 其互动类型在字典中标记 counts_as_effective=true；
  (2) 该类型要求的判定条件全部满足（对方回应 / 供需双方确认）；
  (3) 该记录不是系统自动产生；
  (4) 该记录含实质沟通内容。
命中时按该类型的 weight 计入有效互动权重和；未命中时有效互动权重记 0，
其字典权重降级为「触达活跃参考权重」，不进入有效互动权重和。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from .loader import get_channel, get_interaction_type, load_interaction_types
from .models import InteractionRecord, Judgement

RULE_TYPE_NOT_EFFECTIVE = "R1"
RULE_SYSTEM_GENERATED = "R2"
RULE_NO_SUBSTANTIVE = "R3"
RULE_NO_COUNTERPART_RESPONSE = "R4"
RULE_NO_BOTH_CONFIRMATION = "R5"
RULE_EFFECTIVE = "R6"


@dataclass(frozen=True)
class InteractionScore:
    """一批互动的汇总结果。"""

    total_records: int = 0
    effective_records: int = 0
    effective_weight_sum: Decimal = Decimal("0")
    reference_weight_sum: Decimal = Decimal("0")
    effective_by_type: dict[str, int] = field(default_factory=dict)
    effective_by_channel: dict[str, int] = field(default_factory=dict)

    @property
    def average_effective_weight(self) -> Decimal:
        if self.effective_records == 0:
            return Decimal("0")
        return (self.effective_weight_sum / Decimal(self.effective_records)).quantize(Decimal("0.01"))


def active_interaction_type_codes() -> set[str]:
    """字典里标记为计入有效互动的互动类型编码集合（供上游表单做下拉过滤）。"""
    doc, _ = load_interaction_types()
    return {item.code for item in doc.items if item.counts_as_effective}


def judge(record: InteractionRecord) -> Judgement:
    """判定一条互动记录是否计入有效互动。"""
    itype = get_interaction_type(record.interaction_type_code)
    channel = get_channel(record.channel_code)
    applied: list[str] = []

    if not itype.counts_as_effective:
        applied.append(RULE_TYPE_NOT_EFFECTIVE)
        if record.system_generated:
            applied.append(RULE_SYSTEM_GENERATED)
        return Judgement(
            effective=False,
            weight=Decimal("0"),
            reference_weight=itype.weight,
            applied_rules=applied,
            reason=(
                f"互动类型 {itype.name}({itype.code}) 按字典标记不计入有效互动，"
                f"渠道 {channel.name}({channel.code}) 不改变该结论；"
                f"其权重 {itype.weight} 仅计入触达活跃参考分。"
            ),
        )

    if record.system_generated:
        applied.append(RULE_SYSTEM_GENERATED)
    if not record.substantive:
        applied.append(RULE_NO_SUBSTANTIVE)
    if itype.requires_counterpart_response and not record.counterpart_responded:
        applied.append(RULE_NO_COUNTERPART_RESPONSE)
    if itype.requires_both_confirmation and not record.both_sides_confirmed:
        applied.append(RULE_NO_BOTH_CONFIRMATION)

    if applied:
        reasons = {
            RULE_SYSTEM_GENERATED: "该记录由系统自动产生，无人工沟通参与",
            RULE_NO_SUBSTANTIVE: "该记录无实质沟通内容",
            RULE_NO_COUNTERPART_RESPONSE: f"{itype.name}要求对方有回应，本次未获回应",
            RULE_NO_BOTH_CONFIRMATION: f"{itype.name}要求供需双方确认，本次未全部确认",
        }
        detail = "；".join(reasons[r] for r in applied)
        return Judgement(
            effective=False,
            weight=Decimal("0"),
            reference_weight=itype.weight,
            applied_rules=applied,
            reason=f"不计入有效互动：{detail}。",
        )

    applied.append(RULE_EFFECTIVE)
    return Judgement(
        effective=True,
        weight=itype.weight,
        reference_weight=Decimal("0"),
        applied_rules=applied,
        reason=(
            f"计入有效互动：类型 {itype.name}({itype.code}) 标记 counts_as_effective=true，"
            f"判定条件全部满足，按权重 {itype.weight} 计入。"
        ),
    )


def score_interactions(records: list[InteractionRecord]) -> InteractionScore:
    """汇总一批互动记录的健康分基础指标。"""
    effective_by_type: dict[str, int] = {}
    effective_by_channel: dict[str, int] = {}
    effective_weight_sum = Decimal("0")
    reference_weight_sum = Decimal("0")
    effective_records = 0

    for record in records:
        result = judge(record)
        if result.effective:
            effective_records += 1
            effective_weight_sum += result.weight
            effective_by_type[record.interaction_type_code] = effective_by_type.get(record.interaction_type_code, 0) + 1
            effective_by_channel[record.channel_code] = effective_by_channel.get(record.channel_code, 0) + 1
        else:
            reference_weight_sum += result.reference_weight

    return InteractionScore(
        total_records=len(records),
        effective_records=effective_records,
        effective_weight_sum=effective_weight_sum,
        reference_weight_sum=reference_weight_sum,
        effective_by_type=effective_by_type,
        effective_by_channel=effective_by_channel,
    )
