"""Tests for the conversations endpoints."""

import pytest
from pydantic import ValidationError

from api.models.requests import CalendarPeriodRequest
from api.models.responses import CalendarPeriodResponse
from chatgpt_archive import db


class TestListConversations:
    """Tests for GET /api/conversations endpoint."""

    @pytest.mark.asyncio
    async def test_list_conversations_returns_200(self, client):
        """Test that listing conversations returns 200."""
        response = await client.get("/api/conversations")

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_list_conversations_returns_items(self, client):
        """Test that listing returns the expected structure."""
        response = await client.get("/api/conversations")

        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "limit" in data
        assert "offset" in data

    @pytest.mark.asyncio
    async def test_list_conversations_contains_sample_data(self, client):
        """Test that sample conversations are returned."""
        response = await client.get("/api/conversations")

        data = response.json()
        assert data["total"] == 3  # We have 3 sample conversations
        assert len(data["items"]) == 3
        assert {item["id"] for item in data["items"]} == {
            "conv-001-test",
            "conv-002-test",
            "conv-003-test",
        }

    @pytest.mark.asyncio
    async def test_list_conversations_pagination_limit(self, client):
        """Test pagination with limit parameter."""
        response = await client.get("/api/conversations?limit=2")

        data = response.json()
        assert len(data["items"]) == 2
        assert data["limit"] == 2
        # Default ordering is date desc: conv-003 then conv-002.
        assert [item["id"] for item in data["items"]] == [
            "conv-003-test",
            "conv-002-test",
        ]

    @pytest.mark.asyncio
    async def test_list_conversations_pagination_offset(self, client):
        """Test pagination with offset parameter."""
        response = await client.get("/api/conversations?offset=2")

        data = response.json()
        assert len(data["items"]) == 1  # 3 total - 2 offset = 1 remaining
        assert data["offset"] == 2
        assert data["items"][0]["id"] == "conv-001-test"

    @pytest.mark.asyncio
    async def test_list_conversations_sorted_by_date(self, client):
        """Test sorting by date descending (default)."""
        response = await client.get("/api/conversations?sort_by=date&order=desc")

        data = response.json()
        items = data["items"]
        # Most recent first (conv-003 has highest create_time)
        assert items[0]["id"] == "conv-003-test"

    @pytest.mark.asyncio
    async def test_list_conversations_accepts_initiated_date_sort(self, client):
        """Test initiated-date sort is accepted as an explicit alias."""
        response = await client.get(
            "/api/conversations?sort_by=initiated_date&order=desc"
        )

        assert response.status_code == 200
        data = response.json()
        assert [item["id"] for item in data["items"]] == [
            "conv-003-test",
            "conv-002-test",
            "conv-001-test",
        ]

    @pytest.mark.asyncio
    async def test_list_conversations_accepts_updated_date_sort(self, client):
        """Test updated-date sort is accepted on the list endpoint."""
        response = await client.get("/api/conversations?sort_by=updated_date&order=asc")

        assert response.status_code == 200
        data = response.json()
        update_times = [item["update_time"] for item in data["items"]]
        assert update_times == sorted(update_times)

    @pytest.mark.asyncio
    async def test_list_conversations_includes_required_fields(self, client):
        """Test that conversation items include all required fields."""
        response = await client.get("/api/conversations")

        data = response.json()
        item = data["items"][0]
        assert "id" in item
        assert "title" in item
        assert "create_time" in item
        assert "message_count" in item
        assert "tags" in item
        assert "is_favorite" in item


class TestGetConversation:
    """Tests for GET /api/conversations/{id} endpoint."""

    @pytest.mark.asyncio
    async def test_get_conversation_by_id(self, client):
        """Test getting a single conversation by ID."""
        response = await client.get("/api/conversations/conv-001-test")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "conv-001-test"
        assert data["title"] == "Test Conversation 1"

    @pytest.mark.asyncio
    async def test_get_conversation_includes_messages(self, client):
        """Test that conversation detail includes messages."""
        response = await client.get("/api/conversations/conv-001-test")

        data = response.json()
        assert "messages" in data
        assert len(data["messages"]) == 2

    @pytest.mark.asyncio
    async def test_get_conversation_messages_have_required_fields(self, client):
        """Test that messages have required fields."""
        response = await client.get("/api/conversations/conv-001-test")

        data = response.json()
        first, second = data["messages"]
        assert first["id"] == "msg-001"
        assert first["role"] == "user"
        assert first["content"] == "Hello, how are you?"
        assert second["id"] == "msg-002"
        assert second["role"] == "assistant"
        assert "thank you" in second["content"]

    @pytest.mark.asyncio
    async def test_get_conversation_not_found(self, client):
        """Test getting a non-existent conversation returns 404."""
        response = await client.get("/api/conversations/non-existent-id")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_conversation_404_has_error_detail(self, client):
        """Test that 404 response includes error detail."""
        response = await client.get("/api/conversations/non-existent-id")

        data = response.json()
        assert "detail" in data


class TestListConversationsEmpty:
    """Tests for empty database scenarios."""

    @pytest.mark.asyncio
    async def test_list_empty_database(self, monkeypatch, tmp_path):
        """Test listing conversations when database is empty."""
        from httpx import ASGITransport, AsyncClient

        from chatgpt_archive import db

        empty_db = tmp_path / "empty.db"
        conn = db.init_db(empty_db)
        conn.close()

        monkeypatch.setenv("CHATGPT_ARCHIVE_DB", str(empty_db))
        monkeypatch.setenv("DB_PATH", str(empty_db))

        from api.main import app

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/conversations")

        # Should still return 200 with empty items
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["items"] == []


class TestDateBrowseContracts:
    """Foundational contract tests for date-browsing models."""

    def test_calendar_period_request_accepts_valid_params(self):
        """Calendar request model should accept the contract shape."""
        params = CalendarPeriodRequest(
            period_unit="month",
            period_start="2026-05-01",
            timezone="Europe/London",
            range_start="2026-05-01",
            range_end="2026-05-31",
        )

        assert params.period_unit == "month"
        assert params.timezone == "Europe/London"

    def test_calendar_period_request_rejects_invalid_timezone(self):
        """Calendar request model should reject invalid IANA timezones."""
        with pytest.raises(ValidationError):
            CalendarPeriodRequest(
                period_unit="week",
                period_start="2026-05-01",
                timezone="Mars/Olympus",
            )

    def test_calendar_period_response_matches_contract_shape(self):
        """Calendar response model should expose the contract fields."""
        response = CalendarPeriodResponse(
            period_unit="month",
            period_start="2026-05-01",
            period_end="2026-05-31",
            timezone="Europe/London",
            days=[
                {
                    "date": "2026-05-01",
                    "conversation_count": 2,
                    "has_conversations": True,
                }
            ],
            unknown_date_count=1,
        )

        assert response.days[0].has_conversations is True
        assert response.unknown_date_count == 1


class TestDateBrowseEndpoints:
    """Tests for the date-browse API endpoints."""

    @pytest.mark.asyncio
    async def test_calendar_endpoint_returns_period_summary(self, client):
        """Calendar endpoint should return day buckets and unknown-date count."""
        response = await client.get(
            "/api/conversations/calendar?period_unit=month&period_start=2023-11-01&timezone=UTC"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["period_unit"] == "month"
        assert data["timezone"] == "UTC"
        assert isinstance(data["days"], list)
        assert "unknown_date_count" in data

    @pytest.mark.asyncio
    async def test_by_date_endpoint_returns_selected_day_results(self, client):
        """Day-detail endpoint should return the selected local day and matching conversations."""
        response = await client.get(
            "/api/conversations/by-date?date=2023-11-14&timezone=UTC&limit=20&offset=0"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["selected_date"] == "2023-11-14"
        assert data["timezone"] == "UTC"
        assert [item["id"] for item in data["items"]] == ["conv-001-test"]

    @pytest.mark.asyncio
    async def test_unknown_date_endpoint_returns_missing_create_time_group(
        self, client, env_with_test_db
    ):
        """Unknown-date endpoint should surface conversations with null create_time."""
        conn = db.init_db(env_with_test_db)
        cursor = conn.execute(
            "INSERT INTO conversations (openai_id, title, create_time, update_time) VALUES (?, ?, ?, ?)",
            ("conv-unknown-test", "Unknown Date", None, 1700301000.0),
        )
        conv_id = cursor.lastrowid
        conn.execute(
            "INSERT INTO messages (conversation_id, openai_id, author_role, content, create_time) VALUES (?, ?, ?, ?, ?)",
            (conv_id, "msg-unknown-test", "user", "No create time", 1700301000.0),
        )
        conn.commit()
        conn.close()

        response = await client.get("/api/conversations/by-date/unknown?limit=20&offset=0")

        assert response.status_code == 200
        data = response.json()
        assert data["label"] == "Unknown date"
        assert [item["id"] for item in data["items"]] == ["conv-unknown-test"]
