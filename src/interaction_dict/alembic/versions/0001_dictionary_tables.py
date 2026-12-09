"""建立字典表与有效互动口径版本表

Revision ID: 0001_dictionary_tables
Revises:
Create Date: 2026-12-09
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001_dictionary_tables"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "dictionary_entry",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("site_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("dictionary", sa.String(length=32), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("counts_as_effective", sa.Boolean(), nullable=False),
        sa.Column("weight", sa.Numeric(precision=6, scale=2), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("record_scope", sa.String(length=16), nullable=True),
        sa.Column("channel_group", sa.String(length=16), nullable=True),
        sa.Column("requires_counterpart_response", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("requires_both_confirmation", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.Comment("互动类型与沟通渠道字典；counts_as_effective 与 weight 为必填列"),
    )
    op.create_index("ix_dictionary_entry_org_id", "dictionary_entry", ["org_id"])
    op.create_index("ix_dictionary_entry_site_id", "dictionary_entry", ["site_id"])
    op.create_index("ix_dictionary_entry_dictionary", "dictionary_entry", ["dictionary"])
    op.create_index("ix_dictionary_entry_code", "dictionary_entry", ["code"])

    op.create_table(
        "interaction_policy_version",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("site_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("policy", sa.String(length=64), nullable=False),
        sa.Column("version", sa.String(length=32), nullable=False),
        sa.Column("statement", sa.Text(), nullable=False),
        sa.Column("rules", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.Comment("有效互动口径版本；statement 为一段话口径，rules 为 JSON 数组文本"),
    )
    op.create_index("ix_interaction_policy_version_org_id", "interaction_policy_version", ["org_id"])
    op.create_index("ix_interaction_policy_version_site_id", "interaction_policy_version", ["site_id"])


def downgrade() -> None:
    op.drop_index("ix_interaction_policy_version_site_id", table_name="interaction_policy_version")
    op.drop_index("ix_interaction_policy_version_org_id", table_name="interaction_policy_version")
    op.drop_table("interaction_policy_version")
    op.drop_index("ix_dictionary_entry_code", table_name="dictionary_entry")
    op.drop_index("ix_dictionary_entry_dictionary", table_name="dictionary_entry")
    op.drop_index("ix_dictionary_entry_site_id", table_name="dictionary_entry")
    op.drop_index("ix_dictionary_entry_org_id", table_name="dictionary_entry")
    op.drop_table("dictionary_entry")
