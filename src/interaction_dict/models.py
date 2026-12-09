"""字典与口径的 pydantic 数据模型（Python 3.11+ / pydantic 2）。

设计要点：
- counts_as_effective 与 weight 是**必填**字段，缺任一项直接校验失败。
  因此验收标准「每个互动类型都写明是否计入有效互动与权重」由类型系统保证，
  而不是靠人工检查——CI 里跑一遍加载就能把缺字段的字典挡住。
- weight 用 Decimal 表达，避免浮点累加误差影响互动健康分。
- 互动类型额外带两个判定条件开关（是否需要对方回应 / 是否需要双方确认），
  有效互动口径的规则表与判定引擎都基于它们。
"""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

CODE_PATTERN = r"^[A-Z][A-Z0-9_]{2,63}$"


class DictionaryItem(BaseModel):
    """单条字典项。counts_as_effective 与 weight 必须显式给出。"""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(..., pattern=CODE_PATTERN, description="稳定编码，发布后只增不改")
    name: str = Field(..., min_length=1, description="中文名称")
    counts_as_effective: bool = Field(..., description="是否计入有效互动次数与有效互动权重和")
    weight: Decimal = Field(..., ge=Decimal("0"), description="互动权重（建议初值）")
    description: str = Field(..., min_length=1, description="口径说明")
    sort_order: int = Field(..., ge=0, description="展示顺序")
    record_scope: Literal["人工", "系统"] | None = Field(
        default=None, description="记录来源：人工录入 / 系统自动（仅互动类型字典使用）"
    )
    channel_group: Literal["线下", "线上"] | None = Field(
        default=None, description="渠道分组（仅沟通渠道字典使用）"
    )
    requires_counterpart_response: bool = Field(
        default=False, description="计入有效互动是否要求对方有回应（仅互动类型字典使用）"
    )
    requires_both_confirmation: bool = Field(
        default=False, description="计入有效互动是否要求供需双方都确认（仅互动类型字典使用）"
    )

    @field_validator("name", "description")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("字段不能为空白")
        return v.strip()


class Dictionary(BaseModel):
    """一组字典。"""

    model_config = ConfigDict(extra="forbid")

    dictionary: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    version: str = Field(..., min_length=1)
    updated_at: str = Field(..., min_length=1)
    note: str = Field(..., min_length=1)
    items: list[DictionaryItem] = Field(..., min_length=1)


class InteractionRecord(BaseModel):
    """一条互动记录（判定引擎的输入）。

    counterpart_responded：对方是否回应。
    both_sides_confirmed：供需双方是否都确认。
    substantive：是否存在实质沟通内容（寒暄、留言未读不计）。
    system_generated：是否由系统自动产生。
    """

    model_config = ConfigDict(extra="forbid")

    interaction_type_code: str = Field(..., pattern=CODE_PATTERN)
    channel_code: str = Field(..., pattern=CODE_PATTERN)
    counterpart_responded: bool = False
    both_sides_confirmed: bool = False
    substantive: bool = True
    system_generated: bool = False
    note: str = ""


class Judgement(BaseModel):
    """判定结果。"""

    model_config = ConfigDict(extra="forbid")

    effective: bool
    weight: Decimal = Field(..., ge=Decimal("0"), description="计入有效互动时的权重（不计入时为 0）")
    reference_weight: Decimal = Field(..., ge=Decimal("0"), description="触达活跃参考权重，不进入有效互动权重和")
    applied_rules: list[str] = Field(default_factory=list, description="命中的规则编号")
    reason: str = Field(..., min_length=1)


class PolicyExample(BaseModel):
    """一个虚构判定例子。"""

    model_config = ConfigDict(extra="forbid")

    example_id: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    background: str = Field(..., min_length=1, description="虚构场景描述")
    interaction_type_code: str = Field(..., pattern=CODE_PATTERN)
    channel_code: str = Field(..., pattern=CODE_PATTERN)
    facts: list[str] = Field(..., min_length=1)
    record: InteractionRecord
    expected_effective: bool
    expected_weight: Decimal = Field(..., ge=Decimal("0"))
    expected_reason: str = Field(..., min_length=1)


class Policy(BaseModel):
    """有效互动口径说明。"""

    model_config = ConfigDict(extra="forbid")

    policy: str = Field(..., min_length=1)
    version: str = Field(..., min_length=1)
    updated_at: str = Field(..., min_length=1)
    statement: str = Field(..., min_length=1, description="一段话写清的有效互动口径")
    rules: list[str] = Field(..., min_length=1, description="规则编号 + 规则说明")
    examples: list[PolicyExample] = Field(..., min_length=2, description="至少 2 个虚构判定例子")