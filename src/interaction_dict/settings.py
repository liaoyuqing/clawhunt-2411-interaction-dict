"""配置：只从环境变量读取，不硬编码任何密钥。

本单是字典工单，字典数据是仓库内的静态 JSON，不需要数据库口令。
但按统一技术约定，配置入口统一走环境变量，后续接 CRM / 数据中台时
只需补环境变量即可，不需要改代码。
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Settings:
    """服务配置。所有取值均来自环境变量。"""

    service_name: str = "interaction-dictionary"
    environment: str = "local"
    log_level: str = "INFO"
    # 后续工单接入真实互动记录存储时使用；当前单不连接任何数据库。
    database_url: str | None = None
    redis_url: str | None = None
    extra: dict[str, str] = field(default_factory=dict)


_ENV_KEYS = {
    "service_name": "INTERACTION_DICT_SERVICE_NAME",
    "environment": "INTERACTION_DICT_ENV",
    "log_level": "INTERACTION_DICT_LOG_LEVEL",
    "database_url": "INTERACTION_DICT_DATABASE_URL",
    "redis_url": "INTERACTION_DICT_REDIS_URL",
}


def get_settings() -> Settings:
    """从环境变量读取配置；未设置的可选项为 None。"""
    values: dict[str, str | None] = {}
    for field_name, env_key in _ENV_KEYS.items():
        raw = os.environ.get(env_key)
        values[field_name] = raw if raw not in (None, "") else None
    return Settings(
        service_name=values["service_name"] or "interaction-dictionary",
        environment=values["environment"] or "local",
        log_level=values["log_level"] or "INFO",
        database_url=values["database_url"],
        redis_url=values["redis_url"],
    )
