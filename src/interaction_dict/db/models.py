"""SQLAlchemy 2 数据契约（PostgreSQL 16）。

统一技术约定：业务表统一含 id(UUID)、org_id、site_id、created_at、created_by、
updated_at、deleted_at（软删除）。

本单不要求连数据库，因此这里只给出**数据契约**（表结构）与 Alembic 迁移脚本，
默认不建立任何连接；连接串只从环境变量读取（见 settings.get_settings()）。
后续「会员数据中台与 CRM」工单落库时，直接复用本目录 alembic/ 下的迁移。

字典表用 code 作为业务主键之外的稳定业务键；org_id / site_id 保留统一约定的多租户字段。
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """声明式基类。"""


class DictionaryEntry(Base):
    """字典表：互动类型与沟通渠道统一存放，用 dictionary 区分。"""

    __tablename__ = "dictionary_entry"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False, index=True)
    site_id: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True, index=True)

    dictionary: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    counts_as_effective: Mapped[bool] = mapped_column(Boolean, nullable=False)
    weight: Mapped[float] = mapped_column(Numeric(6, 2), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    record_scope: Mapped[str | None] = mapped_column(String(16), nullable=True)
    channel_group: Mapped[str | None] = mapped_column(String(16), nullable=True)
    requires_counterpart_response: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    requires_both_confirmation: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        {"comment": "互动类型与沟通渠道字典；counts_as_effective 与 weight 为必填列"},
    )


class InteractionPolicyVersion(Base):
    """有效互动口径版本表：口径变更留痕，便于回溯历史互动记录的判定依据。"""

    __tablename__ = "interaction_policy_version"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False, index=True)
    site_id: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True, index=True)

    policy: Mapped[str] = mapped_column(String(64), nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    rules: Mapped[str] = mapped_column(Text, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        {"comment": "有效互动口径版本；statement 为一段话口径，rules 为 JSON 数组文本"},
    )
