"""只读 FastAPI 接口：把两组字典与有效互动口径对外暴露。

设计说明：
- 本单是字典工单，不连数据库、不连 Redis，也不引入任何境外第三方 SDK。
- 配置与密钥只从环境变量读取（见 settings.py）；本服务本身不需要任何密钥。
- 依赖其他工单（会员数据中台 CRM、招商业务员工作台等）的接口一律用桩/mock：
  这里把互动记录的读取抽象成 interaction_repository 协议，默认实现是内存桩，
  真实实现由后续工单替换，替换点见 README「对接点」一节。

路由顺序说明：/api/v1/dictionaries/summary 必须注册在 /api/v1/dictionaries/{dictionary}
之前，否则会被 {dictionary} 通配路由抢先匹配（FastAPI 按注册顺序匹配）。
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from .engine import active_interaction_type_codes, judge, score_interactions
from .formats import fmt_decimal, fmt_weight
from .loader import get_channel, get_interaction_type, load_channels, load_interaction_types, load_policy
from .models import InteractionRecord, Judgement
from .repository import InMemoryInteractionRepository, interaction_repository
from .settings import get_settings

app = FastAPI(
    title="会员空间平台 · 互动类型与沟通渠道字典",
    version="1.0.0",
    description="S1-DD-028 数据字典服务：互动类型字典、沟通渠道字典、有效互动口径说明与判定接口。",
)


BRAND = "会员空间平台"

VERSION = "1.0.0"


def _item_payload(item: Any, dictionary: str) -> dict[str, Any]:
    """单条字典项的标准返回体：权重与参考权重都是定点字符串。"""
    payload = item.model_dump()
    payload["weight"] = fmt_weight(item.weight)
    payload["dictionary"] = dictionary
    return payload


@app.get("/healthz")
def healthz() -> dict[str, Any]:
    """健康检查：不依赖数据库与缓存。"""
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.service_name,
        "version": VERSION,
        "interaction_types": len(load_interaction_types()[0].items),
        "channels": len(load_channels()[0].items),
    }


@app.get("/api/v1/meta/services")
def services() -> dict[str, Any]:
    """蓝图用服务卡：字典服务供下游工单消费的接口清单。"""
    type_doc, _ = load_interaction_types()
    channel_doc, _ = load_channels()
    return {
        "service": "interaction-dictionary",
        "brand": BRAND,
        "version": VERSION,
        "consumers": ["会员数据中台与 CRM", "招商业务员工作台", "管理驾驶舱", "微信小程序会员端"],
        "capabilities": [
            {"name": "互动类型字典查询", "method": "GET", "path": "/api/v1/dictionaries/interaction_type"},
            {"name": "沟通渠道字典查询", "method": "GET", "path": "/api/v1/dictionaries/channel"},
            {"name": "有效互动口径查询", "method": "GET", "path": "/api/v1/policies/effective-interaction"},
            {"name": "单条互动有效性判定", "method": "POST", "path": "/api/v1/interactions/judge"},
            {"name": "批量互动健康分基础指标", "method": "POST", "path": "/api/v1/interactions/score"},
        ],
        "counts": {"interaction_types": len(type_doc.items), "channels": len(channel_doc.items)},
        "naming": {
            "interaction_type_prefix": "ITV_",
            "channel_prefix": "CH_",
            "code_rule": "大写字母 + 下划线，发布后只增不改",
        },
    }


@app.get("/api/v1/dictionaries/summary")
def dictionaries_summary() -> dict[str, Any]:
    """两张字典的汇总：条目数、有效项数、权重区间。"""
    summary: dict[str, Any] = {}
    for name, loader in (("interaction_type", load_interaction_types), ("channel", load_channels)):
        doc, _ = loader()
        weights = [i.weight for i in doc.items]
        summary[name] = {
            "title": doc.title,
            "version": doc.version,
            "total_items": len(doc.items),
            "effective_items": sum(1 for i in doc.items if i.counts_as_effective),
            "min_weight": fmt_weight(min(weights)),
            "max_weight": fmt_weight(max(weights)),
            "weight_sum": fmt_weight(sum(weights, Decimal("0"))),
        }
    return summary


@app.get("/api/v1/dictionaries/{dictionary}")
def get_dictionary(dictionary: str) -> dict[str, Any]:
    """按 dictionary 取字典：interaction_type 或 channel。"""
    if dictionary == "interaction_type":
        doc, _ = load_interaction_types()
    elif dictionary == "channel":
        doc, _ = load_channels()
    else:
        raise HTTPException(status_code=404, detail="未知字典: " + dictionary)
    return {
        "dictionary": doc.dictionary,
        "title": doc.title,
        "version": doc.version,
        "updated_at": doc.updated_at,
        "note": doc.note,
        "items": [_item_payload(i, doc.dictionary) for i in doc.items],
    }


@app.get("/api/v1/dictionaries/interaction_type/{code}")
def get_interaction_type_api(code: str) -> dict[str, Any]:
    doc, _ = load_interaction_types()
    for item in doc.items:
        if item.code == code:
            return _item_payload(item, "interaction_type")
    raise HTTPException(status_code=404, detail="未知互动类型编码: " + code)


@app.get("/api/v1/dictionaries/channel/{code}")
def get_channel_api(code: str) -> dict[str, Any]:
    doc, _ = load_channels()
    for item in doc.items:
        if item.code == code:
            return _item_payload(item, "channel")
    raise HTTPException(status_code=404, detail="未知沟通渠道编码: " + code)


@app.get("/api/v1/policies/effective-interaction")
def get_effective_policy() -> dict[str, Any]:
    """有效互动口径说明：段落口径 + 规则表 + 虚构判定例子。"""
    policy = load_policy()
    payload = policy.model_dump()
    payload["examples"] = [
        {
            **example.model_dump(),
            "expected_weight": fmt_weight(example.expected_weight),
            "record": example.record.model_dump(),
        }
        for example in policy.examples
    ]
    return payload


@app.post("/api/v1/interactions/judge")
def judge_interaction(record: InteractionRecord) -> dict[str, Any]:
    """判定单条互动记录是否计入有效互动。"""
    try:
        result = judge(record)
    except Exception as exc:  # 未知编码
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    payload = result.model_dump()
    payload["weight"] = fmt_weight(result.weight)
    payload["reference_weight"] = fmt_weight(result.reference_weight)
    return payload


@app.post("/api/v1/interactions/score")
def score_interaction_batch(records: list[InteractionRecord]) -> dict[str, Any]:
    """批量计算互动健康分基础指标（桩数据来源，见 repository.py）。"""
    try:
        result = score_interactions(records)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "total_records": result.total_records,
        "effective_records": result.effective_records,
        "effective_weight_sum": fmt_weight(result.effective_weight_sum),
        "reference_weight_sum": fmt_weight(result.reference_weight_sum),
        "average_effective_weight": fmt_weight(result.average_effective_weight),
        "effective_by_type": result.effective_by_type,
        "effective_by_channel": result.effective_by_channel,
    }


class DictionaryValidationRequest(BaseModel):
    """批量校验互动记录引用的编码是否存在于字典。"""

    model_config = ConfigDict(extra="forbid")

    interaction_type_code: str = Field(..., min_length=1)
    channel_code: str = Field(..., min_length=1)


@app.post("/api/v1/interactions/validate-codes")
def validate_codes(records: list[DictionaryValidationRequest]) -> dict[str, Any]:
    """上游（CRM / 工作台）批量贴编码前先校验，避免脏数据进库。"""
    type_doc, type_index = load_interaction_types()
    channel_doc, channel_index = load_channels()
    active = active_interaction_type_codes()
    results: list[dict[str, Any]] = []
    for record in records:
        type_item = type_index.get(record.interaction_type_code)
        channel_item = channel_index.get(record.channel_code)
        results.append(
            {
                "interaction_type_code": record.interaction_type_code,
                "channel_code": record.channel_code,
                "interaction_type_exists": type_item is not None,
                "channel_exists": channel_item is not None,
                "interaction_type_name": type_item.name if type_item else None,
                "channel_name": channel_item.name if channel_item else None,
                "counts_as_effective": bool(type_item and type_item.counts_as_effective),
                "eligible_for_effective_form": record.interaction_type_code in active,
            }
        )
    return {
        "total": len(results),
        "exists_count": sum(1 for r in results if r["interaction_type_exists"] and r["channel_exists"]),
        "results": results,
    }


@app.get("/api/v1/interactions/sample-records")
def sample_records(limit: int = Query(default=5, ge=1, le=50)) -> dict[str, Any]:
    """桩数据源里的虚构互动记录样例，供前端联调与自测使用。"""
    repo = interaction_repository()
    records = repo.list_records(limit=limit)
    return {
        "source": type(repo).__name__,
        "records": [r.model_dump() for r in records],
    }


__all__ = [
    "app",
    "BRAND",
    "InMemoryInteractionRepository",
    "Judgement",
    "get_channel",
    "get_interaction_type",
]
