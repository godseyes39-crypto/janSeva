from __future__ import annotations

import time

from fastapi.testclient import TestClient

API = "/api/v1"


def _wait_for_analysis(client: TestClient, headers: dict[str, str], grievance_id: str) -> dict:
    for _ in range(40):
        body = client.get(f"{API}/grievances/{grievance_id}", headers=headers).json()
        if body["status"] not in {"SUBMITTED", "ANALYZING"}:
            return body
        time.sleep(0.25)
    raise AssertionError("grievance was never analysed")


def test_health(client: TestClient) -> None:
    assert client.get("/health").json()["status"] == "ok"


def test_anonymous_access_is_rejected(client: TestClient) -> None:
    assert client.get(f"{API}/citizens/grievances").status_code == 401


def test_citizen_cannot_reach_officer_queue(client: TestClient, citizen_headers) -> None:
    assert client.get(f"{API}/officer/grievances", headers=citizen_headers).status_code == 403


def test_citizen_cannot_reach_analytics(client: TestClient, citizen_headers) -> None:
    assert client.get(f"{API}/analytics/overview", headers=citizen_headers).status_code == 403


def test_grievance_lifecycle(client: TestClient, citizen_headers, road_officer_headers) -> None:
    created = client.post(
        f"{API}/grievances",
        headers=citizen_headers,
        json={
            "text": "A large pothole has appeared on Karve Road and two bikes have already skidded",
            "address_text": "Karve Road, Kothrud, Pune",
            "latitude": 18.5074,
            "longitude": 73.8077,
        },
    )
    assert created.status_code == 201, created.text
    grievance_id = created.json()["id"]
    assert created.json()["grievance_number"].startswith("GRV-")

    analysed = _wait_for_analysis(client, citizen_headers, grievance_id)
    assert analysed["category"]["code"] == "ROAD"
    assert analysed["department"] is not None
    assert analysed["priority"] in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
    assert analysed["ai_routing_reason"]
    assert analysed["deadline"]

    timeline = client.get(f"{API}/grievances/{grievance_id}/timeline", headers=citizen_headers)
    assert timeline.status_code == 200
    assert timeline.json()[0]["new_status"] == "SUBMITTED"

    lookup = client.get(
        f"{API}/grievances/by-number/{analysed['grievance_number']}", headers=citizen_headers
    )
    assert lookup.status_code == 200

    resolved = client.put(
        f"{API}/officer/grievances/{grievance_id}/status",
        headers=road_officer_headers,
        json={"status": "RESOLVED", "remarks": "Pothole filled"},
    )
    assert resolved.status_code == 200, resolved.text
    assert resolved.json()["status"] == "RESOLVED"

    feedback = client.post(
        f"{API}/grievances/{grievance_id}/feedback",
        headers=citizen_headers,
        json={"rating": 5, "resolved_successfully": True, "comment": "Fast work"},
    )
    assert feedback.status_code == 201, feedback.text

    reopened = client.post(
        f"{API}/grievances/{grievance_id}/reopen",
        headers=citizen_headers,
        json={"reason": "The pothole opened up again after the rain"},
    )
    assert reopened.status_code == 200
    assert reopened.json()["status"] == "REOPENED"


def test_duplicate_is_merged(client: TestClient, citizen_headers) -> None:
    text = "Overflowing sewage drain near Baner bus stop is spreading a bad smell everywhere"
    first = client.post(
        f"{API}/grievances",
        headers=citizen_headers,
        json={"text": text, "latitude": 18.5590, "longitude": 73.7868},
    ).json()
    _wait_for_analysis(client, citizen_headers, first["id"])

    second = client.post(
        f"{API}/grievances",
        headers=citizen_headers,
        json={"text": text, "latitude": 18.5591, "longitude": 73.7869},
    ).json()
    merged = _wait_for_analysis(client, citizen_headers, second["id"])
    assert merged["duplicate_of_id"] == first["id"]
    assert merged["status"] == "CLOSED"


def test_notifications_and_analytics(client: TestClient, citizen_headers, admin_headers) -> None:
    notifications = client.get(f"{API}/notifications", headers=citizen_headers)
    assert notifications.status_code == 200
    assert len(notifications.json()) > 0

    overview = client.get(f"{API}/analytics/overview", headers=admin_headers).json()
    assert overview["total"] > 0
    assert {item["label"] for item in overview["by_priority"]}

    hotspots = client.get(f"{API}/analytics/hotspots", headers=admin_headers)
    assert hotspots.status_code == 200
