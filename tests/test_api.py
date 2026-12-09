"""FastAPI 接口测试（只读字典服务）。"""

from __future__ import annotations

from fastapi.testclient import TestClient

from interaction_dict.api import app

client = TestClient(app)


def test_healthz():
    response = client.get("/healthz")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["channels"] >= 7


def test_get_interaction_type_dictionary():
    response = client.get("/api/v1/dictionaries/interaction_type")
    assert response.status_code == 200
    body = response.json()
    assert body["dictionary"] == "interaction_type"
    assert len(body["items"]) >= 5
    for item in body["items"]:
        assert "counts_as_effective" in item
        assert "weight" in item
        assert item["description"].strip()


def test_get_channel_dictionary():
    response = client.get("/api/v1/dictionaries/channel")
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) >= 7
    names = {item["name"] for item in body["items"]}
    for required in ["面谈", "电话", "企业微信", "个人微信", "邮件", "小程序消息", "活动现场"]:
        assert required in names


def test_unknown_dictionary_returns_404():
    response = client.get("/api/v1/dictionaries/unknown")
    assert response.status_code == 404


def test_get_single_entries():
    assert client.get("/api/v1/dictionaries/interaction_type/ITV_FACE_TO_FACE").status_code == 200
    assert client.get("/api/v1/dictionaries/channel/CH_WECOM").status_code == 200
    assert client.get("/api/v1/dictionaries/interaction_type/ITV_NOPE").status_code == 404


def test_effective_policy_endpoint_has_statement_and_examples():
    response = client.get("/api/v1/policies/effective-interaction")
    assert response.status_code == 200
    body = response.json()
    assert len(body["statement"]) > 80
    assert len(body["examples"]) >= 2
    for example in body["examples"]:
        assert example["expected_effective"] in (True, False)
        assert "expected_reason" in example


def test_judge_endpoint():
    response = client.post(
        "/api/v1/interactions/judge",
        json={
            "interaction_type_code": "ITV_ONLINE_MESSAGE",
            "channel_code": "CH_WECOM",
            "counterpart_responded": True,
            "substantive": True,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["effective"] is True
    assert body["weight"] == "1.00"


def test_judge_endpoint_rejects_unknown_type():
    response = client.post(
        "/api/v1/interactions/judge",
        json={"interaction_type_code": "ITV_UNKNOWN", "channel_code": "CH_WECOM"},
    )
    assert response.status_code == 400


def test_score_endpoint():
    response = client.post(
        "/api/v1/interactions/score",
        json=[
            {
                "interaction_type_code": "ITV_FACE_TO_FACE",
                "channel_code": "CH_FACE_TO_FACE",
                "counterpart_responded": True,
            },
            {
                "interaction_type_code": "ITV_SYSTEM_EVENT",
                "channel_code": "CH_MINI_PROGRAM",
                "system_generated": True,
            },
        ],
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total_records"] == 2
    assert body["effective_records"] == 1
    assert body["effective_weight_sum"] == "3.00"


def test_sample_records_endpoint_uses_stub():
    response = client.get("/api/v1/interactions/sample-records")
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "InMemoryInteractionRepository"
    assert len(body["records"]) >= 3


def test_dictionaries_summary_endpoint():
    response = client.get("/api/v1/dictionaries/summary")
    assert response.status_code == 200
    body = response.json()
    assert body["channel"]["total_items"] >= 7
    assert body["interaction_type"]["total_items"] >= 5


def test_services_metadata_endpoint():
    """蓝图用服务卡：下游工单按这张卡接入。"""
    response = client.get("/api/v1/meta/services")
    assert response.status_code == 200
    body = response.json()
    assert body["service"] == "interaction-dictionary"
    assert body["counts"]["channels"] >= 7
    paths = {c["path"] for c in body["capabilities"]}
    assert "/api/v1/dictionaries/channel" in paths
    assert "/api/v1/policies/effective-interaction" in paths


def test_validate_codes_endpoint_flags_unknown_codes():
    """上游贴编码前先校验：不存在的编码要被逐条标出来，不能静默放过。"""
    response = client.post(
        "/api/v1/interactions/validate-codes",
        json=[
            {"interaction_type_code": "ITV_FACE_TO_FACE", "channel_code": "CH_WECOM"},
            {"interaction_type_code": "ITV_NOT_EXIST", "channel_code": "CH_WECOM"},
            {"interaction_type_code": "ITV_SYSTEM_EVENT", "channel_code": "CH_NOT_EXIST"},
        ],
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert body["exists_count"] == 1
    assert body["results"][0]["channel_name"] == "企业微信"
    assert body["results"][0]["eligible_for_effective_form"] is True
    assert body["results"][1]["interaction_type_exists"] is False
    assert body["results"][2]["channel_exists"] is False
    assert body["results"][2]["counts_as_effective"] is False


def test_weights_are_fixed_point_strings():
    """权重一律以定点字符串返回，避免前端拿到 2.5 / 2.50 两种浮点表示。"""
    body = client.get("/api/v1/dictionaries/channel").json()
    for item in body["items"]:
        weight = item["weight"]
        assert isinstance(weight, str)
        assert weight.count(".") == 1
        assert len(weight.split(".")[1]) == 2, weight
    face = client.get("/api/v1/dictionaries/channel/CH_FACE_TO_FACE").json()
    assert face["weight"] == "3.00"


def test_client_module_talks_to_app():
    """下游客户端：单文件标准库实现，对同一 app 可用。"""
    from interaction_dict.client import InteractionDictionaryClient

    original = InteractionDictionaryClient._request

    def fake_request(self, method, path, payload=None):  # noqa: ANN001
        if method == "GET":
            response = client.get(path)
        else:
            response = client.post(path, json=payload)
        if response.status_code >= 400:
            raise RuntimeError(path)
        return response.json()

    InteractionDictionaryClient._request = fake_request
    try:
        api_client = InteractionDictionaryClient("http://stub.invalid")
        assert api_client.channel("CH_WECOM")["weight"] == "1.50"
        assert len(api_client.interaction_types()) == 10
        verdict = api_client.judge(
            {
                "interaction_type_code": "ITV_RESOURCE_INTRO",
                "channel_code": "CH_EMAIL",
                "counterpart_responded": True,
            }
        )
        assert verdict["effective"] is False
        assert verdict["applied_rules"] == ["R5"]
    finally:
        InteractionDictionaryClient._request = original


def test_examples_export_is_in_sync_with_policy():
    """examples.json 是口径例子的前端导出，必须与 effective_policy.json 同源。"""
    import json
    from pathlib import Path

    from interaction_dict.loader import load_policy

    data_dir = Path(__file__).resolve().parents[1] / "src" / "interaction_dict" / "data"
    exported = json.loads((data_dir / "examples.json").read_text(encoding="utf-8"))
    policy = load_policy()
    assert [e["example_id"] for e in exported["examples"]] == [e.example_id for e in policy.examples]
    assert len(exported["examples"]) >= 2


def test_client_text_has_no_foreign_sdk_imports():
    """合规：不引入境外第三方 SDK，客户端只用标准库。"""
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "src" / "interaction_dict" / "client.py").read_text(
        encoding="utf-8"
    )
    for banned in ("import requests", "import httpx", "import openai", "import anthropic"):
        assert banned not in source
