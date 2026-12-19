"""Geocoder adapter mapping tests. No network."""

from __future__ import annotations

from datetime import UTC, datetime

from app.infra import nominatim


def test_results_become_candidate_rows_with_expiry() -> None:
    now = datetime(2026, 12, 19, tzinfo=UTC)
    rows = nominatim.to_candidate_rows(
        [
            {
                "place_id": 12345,
                "display_name": "Orange Fuel Station Tanke Ilorin, Nigeria",
                "lat": "8.4848046",
                "lon": "4.5933495",
                "category": "amenity",
                "type": "fuel",
                "address": {"suburb": "Tanke"},
            }
        ],
        address_id="addr-1",
        session_id="sess-1",
        now=now,
    )

    assert len(rows) == 1
    row = rows[0]
    assert row["provider"] == "nominatim"
    assert row["provider_place_id"] == "12345"
    assert row["area_name"] == "Tanke"
    assert row["source_type"] == "geocoder"
    assert row["latitude"] == 8.4848046
    assert row["coords_expires_at"].startswith("2027-01-18")


def test_results_without_coordinates_are_dropped() -> None:
    rows = nominatim.to_candidate_rows(
        [{"place_id": 1, "display_name": "Somewhere without a pin"}],
        address_id="addr-1",
        session_id="sess-1",
    )
    assert rows == []
