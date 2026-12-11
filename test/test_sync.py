import json
import os
from pathlib import Path

import requests_mock

os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("ACTION_NETWORK_GROUP_KEY_MAP", "{}")
os.environ.setdefault("AIRTABLE_PERSONAL_ACCESS_TOKEN", "fake_access_token")
os.environ.setdefault("AIRTABLE_BASE_ID", "fake_base_id")
os.environ.setdefault("SOLIDARITY_TECH_ACCESS_TOKEN", "fake_st_token")

import sync

AIRTABLE_URL = "https://api.airtable.com/v0/fake_base_id/Events"
ST_URL = "https://api.solidarity.tech/v1/events"


def test_st_events_deleted_in_st_get_marked_removed():
    st_events = json.loads((Path(__file__).parent / "data" / "example_solidarity_tech_events.json").read_text())
    existing = {
        "records": [
            {"id": record_id, "createdTime": "2026-11-01T00:00:00.000Z", "fields": {"actionnetwork_id": an_id}}
            for record_id, an_id in [
                ("recStillInST00001", "133550"),
                ("recDeletedInST001", "999999"),
                ("recActionNetwork1", "abc-123"),
            ]
        ]
    }
    patches = []

    def airtable_patch(request, context):
        body = request.json()
        patches.append(body)
        records = [{"id": r.get("id", "recNew"), "createdTime": "2026-12-11T00:00:00.000Z", "fields": r["fields"]}
                   for r in body["records"]]
        if "performUpsert" in body:
            return {"records": records, "createdRecords": [], "updatedRecords": [r["id"] for r in records]}
        return {"records": records}

    with requests_mock.Mocker() as mock:
        mock.get(ST_URL, [{"json": st_events}, {"json": {"data": []}}])
        mock.get(AIRTABLE_URL, json=existing)
        mock.patch(AIRTABLE_URL, json=airtable_patch)

        sync.handle_st_events({})

    removed = [r for p in patches if "performUpsert" not in p for r in p["records"]]
    assert removed == [{"id": "recDeletedInST001", "fields": {"removed": True}}]
