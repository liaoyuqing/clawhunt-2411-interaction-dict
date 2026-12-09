"""起一个本地服务并做真实 HTTP 冒烟，产出 UTF-8 的 evidence/api-smoke.log。

用法（在工程根目录）：
    $env:PYTHONPATH = "src"
    .\\.venv\\Scripts\\python.exe scripts/api_smoke.py

脚本会：
1. 用 uvicorn 启动只读字典服务（127.0.0.1:8099，与证据日志一起留档）；
2. 依次请求健康检查、两张字典、口径说明、单条判定、批量计分、样例记录；
3. 把每一步的 HTTP 状态码与响应体写入 evidence/api-smoke.log，然后关掉服务。
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8099
ROOT = Path(__file__).resolve().parents[1]


def _wait_for_port(timeout: float = 30.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket() as sock:
            sock.settimeout(0.5)
            if sock.connect_ex((HOST, PORT)) == 0:
                return True
        time.sleep(0.3)
    return False


def _request(method: str, path: str, payload: dict | None = None) -> tuple[int, str]:
    url = f"http://{HOST}:{PORT}{path}"
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8")


def main() -> int:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "interaction_dict.api:app", "--host", HOST, "--port", str(PORT)],
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    lines: list[str] = []
    try:
        if not _wait_for_port():
            lines.append("服务未能在 30 秒内就绪")
            return 1
        calls: list[tuple[str, str, dict | None]] = [
            ("GET", "/healthz", None),
            ("GET", "/api/v1/dictionaries/summary", None),
            ("GET", "/api/v1/dictionaries/interaction_type", None),
            ("GET", "/api/v1/dictionaries/channel", None),
            ("GET", "/api/v1/dictionaries/interaction_type/ITV_FACE_TO_FACE", None),
            ("GET", "/api/v1/dictionaries/channel/CH_WECOM", None),
            ("GET", "/api/v1/policies/effective-interaction", None),
            ("GET", "/api/v1/interactions/sample-records?limit=3", None),
            (
                "POST",
                "/api/v1/interactions/judge",
                {
                    "interaction_type_code": "ITV_ONLINE_MESSAGE",
                    "channel_code": "CH_WECOM",
                    "counterpart_responded": True,
                    "both_sides_confirmed": False,
                    "substantive": True,
                    "system_generated": False,
                    "note": "虚构样例：企业微信里的一次有回复的消息往返",
                },
            ),
            (
                "POST",
                "/api/v1/interactions/judge",
                {
                    "interaction_type_code": "ITV_RESOURCE_INTRO",
                    "channel_code": "CH_EMAIL",
                    "counterpart_responded": True,
                    "both_sides_confirmed": False,
                    "substantive": True,
                    "system_generated": False,
                    "note": "虚构样例：资源引荐只得到需求方单方确认",
                },
            ),
            (
                "POST",
                "/api/v1/interactions/score",
                [
                    {
                        "interaction_type_code": "ITV_FACE_TO_FACE",
                        "channel_code": "CH_FACE_TO_FACE",
                        "counterpart_responded": True,
                        "both_sides_confirmed": True,
                        "substantive": True,
                        "system_generated": False,
                    },
                    {
                        "interaction_type_code": "ITV_NO_CONTACT",
                        "channel_code": "CH_PHONE",
                        "counterpart_responded": False,
                        "both_sides_confirmed": False,
                        "substantive": False,
                        "system_generated": False,
                    },
                ],
            ),
        ]
        for method, path, payload in calls:
            status, body = _request(method, path, payload)
            lines.append(f"=== {method} {path} -> HTTP {status}")
            lines.append(body)
            lines.append("")
    finally:
        proc.terminate()
        try:
            server_out, _ = proc.communicate(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
            server_out, _ = proc.communicate()
        lines.append("=== uvicorn 启动日志")
        lines.append((server_out or "").strip())
        out_dir = ROOT / "evidence"
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "api-smoke.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("written evidence/api-smoke.log")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())