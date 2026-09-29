"""Domain decisions and the small Infrai client for an overnight legal digest."""

from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass
from datetime import date
from html import escape
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4


BASE_URL = "https://api.infrai.cc/v1"


@dataclass(frozen=True)
class MatterIntake:
    matter_id: str
    client: str
    record_text: str
    deadline: date | None = None
    signed_delivery_due: bool = False


@dataclass(frozen=True)
class FollowUp:
    matter_id: str
    action: str


class InfraiError(Exception):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


def follow_ups_for(records: list[MatterIntake], today: date) -> list[FollowUp]:
    """Make deadline and signed-delivery work visible before the digest is rendered."""
    actions: list[FollowUp] = []
    for record in records:
        if record.signed_delivery_due:
            actions.append(FollowUp(record.matter_id, "deliver signed document"))
        if record.deadline is not None and record.deadline <= today:
            actions.append(FollowUp(record.matter_id, "contact responsible lawyer about deadline"))
    return actions


class InfraiClient:
    """One credential and one base URL for batch work and the finished PDF."""

    def __init__(self, api_key: str, base_url: str = BASE_URL) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    @classmethod
    def from_environment(cls) -> "InfraiClient":
        return cls(os.environ["INFRAI_API_KEY"])

    def submit_batch(self, requests: list[dict[str, Any]]) -> dict[str, Any]:
        return self._request(
            method="POST",
            path="/ai/batch/submit",
            payload={"requests": requests, "idempotency_key": str(uuid4()), "store": False},
        )

    def batch_results(self, batch_id: str) -> dict[str, Any]:
        return self._request(method="GET", path=f"/ai/batch/results/{batch_id}")

    def render_pdf(self, html: str) -> dict[str, Any]:
        return self._request(
            method="POST",
            path="/pdf/generate",
            payload={
                "html": html,
                "page_size": "A4",
                "orientation": "portrait",
                "store": True,
                "idempotency_key": str(uuid4()),
            },
        )

    def _request(
        self,
        *,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        for attempt in range(4):
            request = Request(
                f"{self.base_url}{path}",
                data=body,
                method=method,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
            )
            try:
                with urlopen(request, timeout=30) as response:
                    raw_body = response.read().decode("utf-8")
                    return self._unwrap(json.loads(raw_body), response.status)
            except HTTPError as error:
                raw_body = error.read().decode("utf-8")
                envelope = self._json_or_none(raw_body)
                if envelope is not None:
                    if not envelope.get("ok"):
                        detail = envelope.get("error", {})
                        raise InfraiError(str(detail.get("code", "REQUEST_REJECTED")), detail, error.code)
                    return self._unwrap(envelope, error.code)
                if error.code == 429 and attempt < 3:
                    time.sleep(self._retry_delay(error.headers.get("Retry-After"), attempt))
                    continue
                raise
            except URLError:
                if attempt == 3:
                    raise
                time.sleep(self._retry_delay(None, attempt))
        raise RuntimeError("request attempts exhausted")

    @staticmethod
    def _unwrap(envelope: dict[str, Any], status: int) -> dict[str, Any]:
        if not envelope.get("ok"):
            detail = envelope.get("error", {})
            raise InfraiError(str(detail.get("code", "REQUEST_REJECTED")), detail, status)
        return dict(envelope.get("data", {}))

    @staticmethod
    def _json_or_none(raw_body: str) -> dict[str, Any] | None:
        try:
            decoded = json.loads(raw_body)
        except json.JSONDecodeError:
            return None
        return decoded if isinstance(decoded, dict) else None

    @staticmethod
    def _retry_delay(retry_after: str | None, attempt: int) -> float:
        try:
            return float(retry_after) if retry_after is not None else 2**attempt
        except ValueError:
            return 2**attempt


def digest_html(records: list[MatterIntake], summary_data: dict[str, Any], today: date) -> str:
    follow_ups = follow_ups_for(records, today)
    rows = "".join(
        f"<li><strong>{escape(item.matter_id)}</strong>: {escape(item.action)}</li>" for item in follow_ups
    ) or "<li>No immediate follow-up.</li>"
    intake = "".join(
        f"<li><strong>{escape(record.matter_id)}</strong> - {escape(record.client)}</li>" for record in records
    )
    batch_output = escape(json.dumps(summary_data, ensure_ascii=True, indent=2))
    return (
        "<h1>Overnight legal-tech digest</h1>"
        f"<p>Prepared for {today.isoformat()}.</p>"
        f"<h2>Matter intake</h2><ul>{intake}</ul>"
        f"<h2>Deadline and delivery follow-up</h2><ul>{rows}</ul>"
        f"<h2>Batch summaries</h2><pre>{batch_output}</pre>"
    )


def records_as_dicts(records: list[MatterIntake]) -> list[dict[str, Any]]:
    return [asdict(record) for record in records]
