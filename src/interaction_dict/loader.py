"""字典与口径的唯一数据源装载器。

数据源是本包 data/ 下的 JSON 文件；本模块负责读文件 → pydantic 校验 → 索引 →
对外暴露只读视图。所有下游（API、文档生成、评分引擎、测试）都只从本模块取数据，
避免同一份口径在多处各写一遍而漂移。
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .models import Dictionary, DictionaryItem, Policy

DATA_DIR = Path(__file__).resolve().parent / "data"
INTERACTION_TYPES_FILE = DATA_DIR / "interaction_types.json"
CHANNELS_FILE = DATA_DIR / "channels.json"
POLICY_FILE = DATA_DIR / "effective_policy.json"


class DictionaryError(RuntimeError):
    """字典数据不满足硬约束时抛出。"""


def _read_json(path: Path) -> dict:
    if not path.exists():
        raise DictionaryError(f"缺少字典数据文件: {path.name}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise DictionaryError(f"字典数据文件不是合法 JSON: {path.name}: {exc}") from exc


def _index(dictionary: Dictionary) -> dict[str, DictionaryItem]:
    index: dict[str, DictionaryItem] = {}
    for item in dictionary.items:
        if item.code in index:
            raise DictionaryError(f"字典 {dictionary.dictionary} 存在重复编码: {item.code}")
        index[item.code] = item
    return index


def load_dictionary(path: Path) -> tuple[Dictionary, dict[str, DictionaryItem]]:
    payload = _read_json(path)
    dictionary = Dictionary.model_validate(payload)
    return dictionary, _index(dictionary)


@lru_cache(maxsize=1)
def load_interaction_types() -> tuple[Dictionary, dict[str, DictionaryItem]]:
    """互动类型字典。"""
    return load_dictionary(INTERACTION_TYPES_FILE)


@lru_cache(maxsize=1)
def load_channels() -> tuple[Dictionary, dict[str, DictionaryItem]]:
    """沟通渠道字典。"""
    return load_dictionary(CHANNELS_FILE)


@lru_cache(maxsize=1)
def load_policy() -> Policy:
    """有效互动口径说明（含虚构判定例子）。"""
    payload = _read_json(POLICY_FILE)
    return Policy.model_validate(payload)


def get_interaction_type(code: str) -> DictionaryItem:
    _, index = load_interaction_types()
    try:
        return index[code]
    except KeyError as exc:
        raise DictionaryError(f"未知互动类型编码: {code}") from exc


def get_channel(code: str) -> DictionaryItem:
    _, index = load_channels()
    try:
        return index[code]
    except KeyError as exc:
        raise DictionaryError(f"未知沟通渠道编码: {code}") from exc


def clear_cache() -> None:
    """测试用：清空装载缓存。"""
    load_interaction_types.cache_clear()
    load_channels.cache_clear()
    load_policy.cache_clear()