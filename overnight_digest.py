"""Run one overnight legal backlog handoff: batch results directly into PDF rendering."""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any

from legal_digest import InfraiClient, MatterIntake, digest_html


def load_records(path: Path) -> list[MatterIntake]:
    raw_records = json.loads(path.read_text(encoding="utf-8"))
    return [
        MatterIntake(
            matter_id=item["matter_id"],
            client=item["client"],
            record_text=item["record_text"],
            deadline=date.fromisoformat(item["deadline"]) if item.get("deadline") else None,
            signed_delivery_due=bool(item.get("signed_delivery_due", False)),
        )
        for item in raw_records
    ]


def run(records: list[MatterIntake], batch_requests: list[dict[str, Any]]) -> dict[str, Any]:
    client = InfraiClient.from_environment()
    submission = client.submit_batch(batch_requests)
    batch_id = str(submission["id"])
    summaries = client.batch_results(batch_id)
    # The same client hands the batch data directly to PDF rendering.
    return client.render_pdf(digest_html(records, summaries, date.today()))


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a legal-tech overnight digest PDF")
    parser.add_argument("records", type=Path, help="JSON list of matter intake records")
    parser.add_argument("batch_requests", type=Path, help="JSON list supplied to ai.batch.submit")
    args = parser.parse_args()
    records = load_records(args.records)
    batch_requests = json.loads(args.batch_requests.read_text(encoding="utf-8"))
    pdf = run(records, batch_requests)
    print(json.dumps(pdf, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
