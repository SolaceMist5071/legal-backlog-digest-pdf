from datetime import date

from legal_digest import FollowUp, MatterIntake, follow_ups_for
from legal_digest import InfraiClient
from unittest.mock import patch


def test_batch_submission_does_not_store_batch() -> None:
    client = InfraiClient("test-key")
    with patch.object(client, "_request", return_value={"id": "batch-1"}) as request:
        client.submit_batch([{"input": "example"}])
    assert request.call_args.kwargs["payload"]["store"] is False


def test_signed_delivery_and_today_deadline_become_explicit_follow_up() -> None:
    records = [
        MatterIntake(
            matter_id="M-104",
            client="Northside Holdings",
            record_text="Executed settlement received.",
            deadline=date(2026, 9, 15),
            signed_delivery_due=True,
        ),
        MatterIntake(
            matter_id="M-105",
            client="Wren Labs",
            record_text="Discovery notes received.",
            deadline=date(2026, 9, 18),
        ),
    ]

    assert follow_ups_for(records, date(2026, 9, 15)) == [
        FollowUp("M-104", "deliver signed document"),
        FollowUp("M-104", "contact responsible lawyer about deadline"),
    ]
