from __future__ import annotations

import json
import socket
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .models import ToolSpec
from .registry import ToolRegistry


@dataclass(frozen=True)
class ExternalEndpoint:
    """One explicitly permitted read-only HTTPS endpoint prefix."""

    url: str
    max_bytes: int = 256_000

    @property
    def parsed(self):
        return urlparse(self.url)


class NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("redirects are not allowed for controlled external tools")


def register_allowlisted_json_reader(registry: ToolRegistry, endpoint: ExternalEndpoint) -> ToolSpec:
    parsed = endpoint.parsed
    if parsed.scheme != "https" or not parsed.hostname or parsed.query or parsed.fragment:
        raise ValueError("external endpoint must be an HTTPS URL without query or fragment")
    if endpoint.max_bytes < 1 or endpoint.max_bytes > 1_000_000:
        raise ValueError("external endpoint max_bytes must be between 1 and 1000000")
    tool_name = "external.read_allowlisted_json"

    def read_json(params: dict[str, Any]) -> dict[str, Any]:
        requested = params.get("url", endpoint.url)
        if requested != endpoint.url:
            raise ValueError("requested URL is not the configured allowlisted endpoint")
        request = Request(requested, headers={"Accept": "application/json", "User-Agent": "nexus-ciel-phase6/1"}, method="GET")
        opener = build_opener(NoRedirectHandler())
        last_error: Exception | None = None
        for attempt in range(2):
            try:
                with opener.open(request, timeout=5.0) as response:
                    if response.status != 200:
                        raise ValueError(f"external endpoint returned HTTP {response.status}")
                    declared = response.headers.get("Content-Length")
                    if declared is not None and int(declared) > endpoint.max_bytes:
                        raise ValueError("external response exceeds configured size limit")
                    raw = response.read(endpoint.max_bytes + 1)
                    if len(raw) > endpoint.max_bytes:
                        raise ValueError("external response exceeds configured size limit")
                    try:
                        payload = json.loads(raw.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        raise ValueError("external response is not valid UTF-8 JSON") from exc
                    if not isinstance(payload, (dict, list)):
                        raise ValueError("external response must be a JSON object or array")
                    return {
                        "response_received": True,
                        "result_verified": False,
                        "verification_note": "HTTP 200 and JSON syntax only; business result remains unverified",
                        "source": requested,
                        "attempts": attempt + 1,
                        "payload": payload,
                    }
            except (HTTPError, URLError, TimeoutError, socket.timeout, OSError) as exc:
                last_error = exc
                if attempt == 1:
                    break
        raise RuntimeError(f"controlled external request failed after 2 attempts: {last_error}") from last_error

    spec = ToolSpec(
        name=tool_name,
        description="Read one preconfigured HTTPS JSON endpoint; no redirects or arbitrary URLs.",
        input_schema={"required": ["url"], "properties": {"url": {"type": "string", "const": endpoint.url}}},
        output_schema={"type": "object", "required": ["response_received", "result_verified", "source"]},
        permissions=["network.read.allowlisted"],
        risk_level="low",
        reversible=True,
        estimated_cost_usd=0.0,
        timeout_s=5.0,
        idempotency_rule="GET is read-only; repeated calls are journaled separately",
        verification_conditions=[{"key": "response_received", "expected": True}],
        access_scope="none",
    )
    registry.register(spec, read_json)
    return spec
