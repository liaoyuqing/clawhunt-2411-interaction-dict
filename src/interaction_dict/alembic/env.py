"""Alembic 环境：连接串只从环境变量读取，不写死在仓库里。

本单不要求连数据库；只有真正执行迁移时才需要设置
INTERACTION_DICT_DATABASE_URL（PostgreSQL 16 + pgvector 实例）。
"""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from interaction_dict.settings import get_settings

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

from interaction_dict.db.base import Base  # noqa: E402  (Alembic 约定: 必须在 config 之后导入)

target_metadata = Base.metadata


def _database_url() -> str:
    url = get_settings().database_url
    if not url:
        raise RuntimeError(
            "未设置 INTERACTION_DICT_DATABASE_URL 环境变量。"
            "本单是字典工单，默认不连数据库；需要建表时再设置该变量后执行 alembic upgrade head。"
        )
    return url


def run_migrations_offline() -> None:
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    section = config.get_section(config.config_ini_section) or {}
    section["sqlalchemy.url"] = _database_url()
    connectable = engine_from_config(section, prefix="sqlalchemy.", poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
