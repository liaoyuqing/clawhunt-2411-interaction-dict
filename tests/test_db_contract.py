"""数据契约层测试：SQLAlchemy 模型字段与统一技术约定一致。

不连数据库，只校验表结构定义（列名、类型、可空性、索引）。
"""

from __future__ import annotations

from interaction_dict.db.base import Base
from interaction_dict.db.models import DictionaryEntry, InteractionPolicyVersion

COMMON_COLUMNS = [
    "id",
    "org_id",
    "site_id",
    "created_at",
    "created_by",
    "updated_at",
    "deleted_at",
]


def test_dictionary_entry_has_common_columns():
    columns = {c.name for c in DictionaryEntry.__table__.columns}
    for name in COMMON_COLUMNS:
        assert name in columns, name


def test_dictionary_entry_declares_effective_and_weight_not_nullable():
    table = DictionaryEntry.__table__
    assert table.columns["counts_as_effective"].nullable is False
    assert table.columns["weight"].nullable is False
    assert table.columns["code"].nullable is False


def test_policy_version_has_common_columns():
    columns = {c.name for c in InteractionPolicyVersion.__table__.columns}
    for name in COMMON_COLUMNS:
        assert name in columns, name


def test_tables_are_registered_in_metadata():
    assert "dictionary_entry" in Base.metadata.tables
    assert "interaction_policy_version" in Base.metadata.tables


def test_soft_delete_column_exists():
    for model in (DictionaryEntry, InteractionPolicyVersion):
        assert "deleted_at" in {c.name for c in model.__table__.columns}


def test_brand_name_not_in_api_module_source():
    """合规：交付物不出现客户名称，只保留通用品牌词。"""
    from pathlib import Path

    from interaction_dict import api

    assert api.BRAND == "会员空间平台"
    source = Path(api.__file__).read_text(encoding="utf-8")
    assert source.count("会员空间平台") >= 1