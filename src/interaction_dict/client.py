"""单文件依赖的标准库客户端：下游工单（CRM、工作台、驾驶舱、小程序会员端）直接拷走即可用。

不依赖 requests / httpx，只用 Python 标准库 urllib，方便复制到任何 Python 3.11+ 服务里；
所有方法都返回 dict / list，调用方自己决定要不要落库。

用法：
    from interaction_dict_client import InteractionDictionaryClient
    client = InteractionDictionaryClient("http://127.0.0.1:8099")
    print(client.channel("CH_WECOM")["weight"])          # -> "1.5"
    print(client.judge({...})["effective"])
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any


class DictionaryClientError(RuntimeError):
    """服务返回非 2xx 时抛出，消息里带状态码与响应体前 200 字。"""


class InteractionDictionaryClient:
    def __init__(self, base_url: str, timeout: float = 10.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _request(self, method: str, path: str, payload: Any = None) -> Any:
        data = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base_url + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:200]
            raise DictionaryClientError(f"{method} {path} -> HTTP {exc.code}: {body}") from exc

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/healthz")

    def services(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/meta/services")

    def interaction_types(self) -> list[dict[str, Any]]:
        return self._request("GET", "/api/v1/dictionaries/interaction_type")["items"]

    def channels(self) -> list[dict[str, Any]]:
        return self._request("GET", "/api/v1/dictionaries/channel")["items"]

    def interaction_type(self, code: str) -> dict[str, Any]:
        return self._request("GET", "/api/v1/dictionaries/interaction_type/" + code)

    def channel(self, code: str) -> dict[str, Any]:
        return self._request("GET", "/api/v1/dictionaries/channel/" + code)

    def policy(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/policies/effective-interaction")

    def judge(self, record: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/interactions/judge", record)

    def score(self, records: list[dict[str, Any]]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/interactions/score", records)

    def validate_codes(self, records: list[dict[str, str]]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/interactions/validate-codes", records)


__all__ = ["DictionaryClientError", "InteractionDictionaryClient"]