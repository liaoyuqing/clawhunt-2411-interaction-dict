"""互动记录读取的桩实现（本工单的依赖桩）。

统一技术约定要求：依赖其他工单的接口时用接口桩或 mock 先行，并在 README 写明对接点。
本单【依赖】为「无」，因此互动记录读取没有真实上游：
- InteractionRepository 是协议（Protocol），声明 list_records(limit)；
- InMemoryInteractionRepository 是默认桩，内置若干条虚构互动记录；
- 后续「会员数据中台与 CRM」「招商业务员工作台」工单完成后，
  新增一个实现同一协议的实现类并替换 interaction_repository() 的返回值即可，
  判定引擎、接口与测试都不需要改。

桩数据全部为虚构内容，不含任何真实个人信息或企业信息。
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from .models import InteractionRecord


@runtime_checkable
class InteractionRepository(Protocol):
    """互动记录读取协议。"""

    def list_records(self, limit: int = 5) -> list[InteractionRecord]:
        """返回互动记录列表。"""
        ...


_SAMPLE_RECORDS: list[InteractionRecord] = [
    InteractionRecord(
        interaction_type_code="ITV_FACE_TO_FACE",
        channel_code="CH_FACE_TO_FACE",
        counterpart_responded=True,
        both_sides_confirmed=False,
        substantive=True,
        system_generated=False,
        note="虚构样例：会员经理与会员企业代表当面沟通需求",
    ),
    InteractionRecord(
        interaction_type_code="ITV_ONLINE_MESSAGE",
        channel_code="CH_WECOM",
        counterpart_responded=True,
        both_sides_confirmed=False,
        substantive=True,
        system_generated=False,
        note="虚构样例：企业微信上的方案往返沟通",
    ),
    InteractionRecord(
        interaction_type_code="ITV_EMAIL",
        channel_code="CH_EMAIL",
        counterpart_responded=False,
        both_sides_confirmed=False,
        substantive=True,
        system_generated=False,
        note="虚构样例：邮件单向发出未获回复",
    ),
    InteractionRecord(
        interaction_type_code="ITV_SYSTEM_EVENT",
        channel_code="CH_MINI_PROGRAM",
        counterpart_responded=False,
        both_sides_confirmed=False,
        substantive=False,
        system_generated=True,
        note="虚构样例：小程序订阅消息自动推送",
    ),
    InteractionRecord(
        interaction_type_code="ITV_NO_CONTACT",
        channel_code="CH_PHONE",
        counterpart_responded=False,
        both_sides_confirmed=False,
        substantive=False,
        system_generated=False,
        note="虚构样例：电话未接通",
    ),
]


class InMemoryInteractionRepository:
    """内存桩实现：返回内置的虚构互动记录。"""

    source_name = "in-memory-stub"

    def __init__(self, records: list[InteractionRecord] | None = None) -> None:
        self._records = list(records if records is not None else _SAMPLE_RECORDS)

    def list_records(self, limit: int = 5) -> list[InteractionRecord]:
        return self._records[:limit]


def interaction_repository() -> InteractionRepository:
    """默认返回桩实现。接入真实存储时在此替换（见 README「对接点」）。"""
    return InMemoryInteractionRepository()
