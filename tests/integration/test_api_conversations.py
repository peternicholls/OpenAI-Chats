"""Integration tests for the conversations API endpoints (T216-T223)."""

import pytest

from chatgpt_archive import db


class TestListConversationsEmpty:
    """API-CONV-001: test_list_conversations_empty."""

    @pytest.mark.asyncio
    async def test_list_conversations_empty(self, initialized_db, monkeypatch, tmp_path):
        """Empty database returns empty items list with total=0."""
        monkeypatch.setenv("CHATGPT_ARCHIVE_DB", str(initialized_db))
        monkeypatch.setenv("DB_PATH", str(initialized_db))

        from api.main import app
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/conversations")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["items"] == []


class TestListConversationsPaginated:
    """API-CONV-002: test_list_conversations_paginated."""

    @pytest.mark.asyncio
    async def test_list_conversations_paginated(self, client):
        """Pagination returns correct slice of conversations."""
        response = await client.get("/api/conversations?limit=2&offset=0")

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 2
        assert data["limit"] == 2
        assert data["offset"] == 0
        assert data["total"] == 3


class TestListConversationsSortedDate:
    """API-CONV-003: test_list_conversations_sorted_date."""

    @pytest.mark.asyncio
    async def test_list_conversations_sorted_date_desc(self, client):
        """Conversations are returned newest-first by default."""
        response = await client.get("/api/conversations?sort_by=date&order=desc")

        assert response.status_code == 200
        data = response.json()
        items = data["items"]
        times = [item["create_time"] for item in items]
        assert times == sorted(times, reverse=True)

    @pytest.mark.asyncio
    async def test_list_conversations_sorted_date_asc(self, client):
        """Conversations are returned oldest-first when order=asc."""
        response = await client.get("/api/conversations?sort_by=date&order=asc")

        assert response.status_code == 200
        data = response.json()
        items = data["items"]
        times = [item["create_time"] for item in items]
        assert times == sorted(times)


class TestListConversationsSortedTitle:
    """API-CONV-004: test_list_conversations_sorted_title."""

    @pytest.mark.asyncio
    async def test_list_conversations_sorted_title(self, client):
        """Conversations can be sorted by title."""
        response = await client.get("/api/conversations?sort_by=title&order=asc")

        assert response.status_code == 200
        data = response.json()
        items = data["items"]
        titles = [item["title"] for item in items]
        assert titles == sorted(titles, key=lambda t: (t or "").lower())


class TestListConversationsDateSortAliases:
    """API-CONV-004A: explicit initiated/updated date sort aliases."""

    @pytest.mark.asyncio
    async def test_list_conversations_sorted_initiated_date(self, client):
        """Explicit initiated-date sort behaves like the legacy date sort."""
        response = await client.get("/api/conversations?sort_by=initiated_date&order=desc")

        assert response.status_code == 200
        data = response.json()
        times = [item["create_time"] for item in data["items"]]
        assert times == sorted(times, reverse=True)

    @pytest.mark.asyncio
    async def test_list_conversations_sorted_updated_date(self, client):
        """Updated-date sort orders by update_time."""
        response = await client.get("/api/conversations?sort_by=updated_date&order=asc")

        assert response.status_code == 200
        data = response.json()
        times = [item["update_time"] for item in data["items"]]
        assert times == sorted(times)


class TestGetConversationExists:
    """API-CONV-005: test_get_conversation_exists."""

    @pytest.mark.asyncio
    async def test_get_conversation_exists(self, client):
        """Fetching an existing conversation returns its full detail."""
        response = await client.get("/api/conversations/conv-001-test")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "conv-001-test"
        assert data["title"] == "Test Conversation 1"
        assert "messages" in data


class TestGetConversationNotFound:
    """API-CONV-006: test_get_conversation_not_found."""

    @pytest.mark.asyncio
    async def test_get_conversation_not_found(self, client):
        """Fetching a non-existent conversation returns 404."""
        response = await client.get("/api/conversations/does-not-exist")

        assert response.status_code == 404


class TestDeleteConversation:
    """API-CONV-007: test_delete_conversation."""

    @pytest.mark.asyncio
    async def test_delete_conversation(self, client):
        """Deleting an existing conversation returns 204 and removes it."""
        delete_resp = await client.delete("/api/conversations/conv-001-test")
        assert delete_resp.status_code == 204

        get_resp = await client.get("/api/conversations/conv-001-test")
        assert get_resp.status_code == 404


class TestDeleteConversationNotFound:
    """API-CONV-008: test_delete_conversation_not_found."""

    @pytest.mark.asyncio
    async def test_delete_conversation_not_found(self, client):
        """Deleting a non-existent conversation returns 404."""
        response = await client.delete("/api/conversations/ghost-id")

        assert response.status_code == 404


class TestDateBrowseEndpoints:
    """API-CONV-009: calendar and day-detail date browse endpoints."""

    @pytest.mark.asyncio
    async def test_calendar_endpoint_returns_visible_period(self, client):
        """Calendar endpoint returns the requested visible period metadata."""
        response = await client.get(
            "/api/conversations/calendar?period_unit=month&period_start=2023-11-01&timezone=UTC"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["period_start"] == "2023-11-01"
        assert data["period_end"] == "2023-11-30"
        assert any(day["date"] == "2023-11-14" for day in data["days"])

    @pytest.mark.asyncio
    async def test_by_date_endpoint_returns_matching_conversation(self, client):
        """Day-detail endpoint returns initiated-date matches for the requested local day."""
        response = await client.get(
            "/api/conversations/by-date?date=2023-11-16&timezone=UTC&limit=20&offset=0"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["selected_date"] == "2023-11-16"
        assert [item["id"] for item in data["items"]] == ["conv-002-test"]

    @pytest.mark.asyncio
    async def test_unknown_date_endpoint_returns_null_create_time_group(
        self, client, env_with_test_db
    ):
        """Unknown-date endpoint returns conversations with missing initiated dates."""
        conn = db.init_db(env_with_test_db)
        cursor = conn.execute(
            "INSERT INTO conversations (openai_id, title, create_time, update_time) VALUES (?, ?, ?, ?)",
            ("conv-unknown-integration", "Unknown Integration Date", None, 1700401000.0),
        )
        conv_id = cursor.lastrowid
        conn.execute(
            "INSERT INTO messages (conversation_id, openai_id, parent_id, author_role, content, create_time) VALUES (?, ?, ?, ?, ?, ?)",
            (conv_id, "msg-unknown-integration", None, "user", "Unknown integration date", 1700401000.0),
        )
        conn.commit()
        conn.close()

        response = await client.get("/api/conversations/by-date/unknown?limit=20&offset=0")

        assert response.status_code == 200
        data = response.json()
        assert data["label"] == "Unknown date"
        assert [item["id"] for item in data["items"]] == ["conv-unknown-integration"]


async def test_inclusive_range_matches_calendar_and_day(client, env_with_test_db):
    with db.get_connection(env_with_test_db) as conn:
        conn.execute("INSERT INTO conversations (openai_id, title) VALUES ('undated', 'Undated')")
    bounds = {"timezone": "Pacific/Kiritimati", "range_start": "2023-11-15", "range_end": "2023-11-15"}
    response = await client.get("/api/conversations/calendar", params={
        **bounds, "period_start": "2023-11-01", "period_unit": "month",
    })
    calendar = response.json()
    assert calendar["unknown_date_count"] == 1
    assert [day["date"] for day in calendar["days"] if day["has_conversations"]] == ["2023-11-15"]
    for day in ("2023-11-14", "2023-11-15"):
        response = await client.get("/api/conversations/by-date", params={**bounds, "date": day})
        assert response.status_code == 200
        assert response.json()["total"] == (1 if day == "2023-11-15" else 0)
    excluded = await client.get("/api/conversations/by-date", params={
        "timezone": bounds["timezone"], "date": "2023-11-15", "range_end": "2023-11-14",
    })
    assert excluded.json()["total"] == 0
    assert (await client.get("/api/conversations/by-date/unknown")).json()["total"] == 1


async def test_adjacent_week_updates_buckets_without_changing_range(client):
    params = {
        "period_unit": "week", "timezone": "UTC", "period_start": "2023-11-05",
        "range_start": "2023-11-14", "selected_date": "2023-11-09",
    }
    response = await client.get("/api/conversations/calendar", params={**params, "direction": "next"})
    assert response.status_code == 200
    calendar = response.json()
    assert (calendar["period_start"], calendar["range_start"]) == ("2023-11-12", "2023-11-14")
    assert calendar["previous_period_start"] == "2023-11-05"
    assert calendar["next_period_start"] == "2023-11-19"
    assert any(day["has_conversations"] for day in calendar["days"])
    assert not any(day["is_selected"] for day in calendar["days"])


async def test_list_date_sort_uses_the_named_timestamp(client, env_with_test_db):
    with db.get_connection(env_with_test_db) as conn:
        conn.execute("DELETE FROM conversations")
        conn.executemany("INSERT INTO conversations (openai_id, create_time, update_time) VALUES (?, ?, ?)", [
            ("started-first", 10, 40), ("started-last", 20, 30), ("unknown", None, None),
        ])
    for field, order in [("initiated_date", ["started-last", "started-first", "unknown"]),
                         ("updated_date", ["started-first", "started-last", "unknown"])]:
        response = await client.get("/api/conversations", params={"sort_by": field, "order": "desc"})
        assert response.status_code == 200
        assert [item["id"] for item in response.json()["items"]] == order


@pytest.mark.parametrize("order", ["asc", "desc"])
@pytest.mark.parametrize("tag", [None, "work"])
async def test_list_all_batches_have_stable_order(client, env_with_test_db, order, tag):
    with db.get_connection(env_with_test_db) as conn:
        conn.execute("DELETE FROM conversations")
        for index in range(205):
            conversation_id = f"batch-{index:03d}"
            conn.execute(
                "INSERT INTO conversations (openai_id, title, create_time) VALUES (?, ?, ?)",
                (conversation_id, "Tied title", None if index < 105 else 1700000000),
            )
            if index < 200:
                db.add_tag(conn, conversation_id, "work")

    expected = [f"batch-{index:03d}" for index in range(200 if tag else 205)]
    if order == "desc":
        expected.reverse()

    params = {"sort_by": "date", "order": order}
    if tag:
        params["tag"] = tag
    response = await client.get("/api/conversations", params={**params, "limit": 101})
    assert response.status_code == 422

    observed = []
    for offset in range(0, len(expected), 100):
        response = await client.get(
            "/api/conversations", params={**params, "limit": 100, "offset": offset}
        )
        assert response.status_code == 200
        page = response.json()
        assert (page["total"], page["offset"], page["limit"]) == (len(expected), offset, 100)
        observed.extend(item["id"] for item in page["items"])

    assert observed == expected
