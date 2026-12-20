"""Tests for the search endpoint."""

import pytest
from pydantic import ValidationError

from api.models.requests import SearchRequest


@pytest.mark.parametrize("mode", ["semantic", "hybrid"])
@pytest.mark.parametrize("field,expected", [
    ("initiated_date", ["unknown", "older", "newer"]),
    ("updated_date", ["older", "newer", "unknown"]),
])
async def test_date_order_applies_before_ranked_search_pagination(client, monkeypatch, mode, field, expected):
    from api.services import archive_service
    from chatgpt_archive.search import SearchResult, SearchResults

    def ranked(conn, query, *args, limit=20, **kwargs):
        size = args[2] if len(args) >= 3 else limit
        rows = [
            SearchResult(1, "unknown", "Unknown", None, "", 1, update_time=40),
            SearchResult(2, "older", "Older", 10, "", 0.8),
            SearchResult(3, "newer", "Newer", 20, "", 0.5, update_time=30),
        ][:size]
        return SearchResults(query, len(rows), rows)

    monkeypatch.setattr(archive_service.settings_service, "get_setting", lambda _: "openai")
    monkeypatch.setattr(archive_service.search_module, f"execute_{mode}_search", ranked)
    for offset, identifier in enumerate(expected):
        response = await client.post("/api/search", json={
            "query": "example", "search_type": mode, "sort_by": field,
            "order": "asc", "limit": 1, "offset": offset,
        })
        assert response.status_code == 200
        assert [item["conversation_id"] for item in response.json()["items"]] == [identifier]
        assert response.json()["total"] == 3


class TestSearch:
    """Tests for POST /api/search endpoint."""

    @pytest.mark.asyncio
    async def test_search_basic_returns_200(self, client):
        """Test that search returns 200."""
        response = await client.post("/api/search", json={"query": "hello"})

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_search_returns_results_structure(self, client):
        """Test that search returns expected structure."""
        response = await client.post("/api/search", json={"query": "hello"})

        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "limit" in data
        assert "offset" in data

    @pytest.mark.asyncio
    async def test_search_finds_matching_content(self, client):
        """Test that search finds conversations with matching content."""
        response = await client.post("/api/search", json={"query": "Python"})

        data = response.json()
        assert data["total"] > 0
        ids = [item["conversation_id"] for item in data["items"]]
        assert "conv-002-test" in ids

    @pytest.mark.asyncio
    async def test_search_empty_results(self, client):
        """Test search with no matches returns empty results."""
        response = await client.post("/api/search", json={"query": "xyznonexistent123"})

        data = response.json()
        assert data["total"] == 0
        assert data["items"] == []

    @pytest.mark.asyncio
    async def test_search_with_limit(self, client):
        """Test search respects limit parameter."""
        response = await client.post(
            "/api/search", json={"query": "Python", "limit": 1}
        )

        data = response.json()
        assert data["limit"] == 1
        assert len(data["items"]) == 1

    @pytest.mark.asyncio
    async def test_search_result_has_required_fields(self, client):
        """Test that search results include required fields."""
        response = await client.post("/api/search", json={"query": "Python"})

        data = response.json()
        item = data["items"][0]
        assert "conversation_id" in item
        assert "title" in item
        assert "update_time" in item
        assert "preview" in item
        assert "match_count" in item

    @pytest.mark.asyncio
    async def test_search_accepts_initiated_date_sort(self, client):
        """Search should accept initiated-date ordering in the request body."""
        response = await client.post(
            "/api/search",
            json={"query": "Python", "sort_by": "initiated_date", "order": "asc"},
        )

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_search_accepts_updated_date_sort(self, client):
        """Search should accept updated-date ordering in the request body."""
        response = await client.post(
            "/api/search",
            json={"query": "Python", "sort_by": "updated_date", "order": "desc"},
        )

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_search_allows_plain_text_with_and(self, client):
        """Natural language queries containing 'and' should not be rejected."""
        response = await client.post("/api/search", json={"query": "hello and python"})

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_search_empty_query_handled(self, client):
        """Test that empty query is rejected by request validation."""
        response = await client.post("/api/search", json={"query": ""})

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_search_missing_query_returns_422(self, client):
        """Test that missing query field returns validation error."""
        response = await client.post("/api/search", json={})

        assert response.status_code == 422  # Validation error


class TestSearchTypes:
    """Tests for different search types."""

    @pytest.mark.asyncio
    async def test_search_keyword_type(self, client):
        """Test keyword search type (default)."""
        response = await client.post(
            "/api/search", json={"query": "machine learning", "search_type": "keyword"}
        )

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_search_invalid_type_handled(self, client):
        """Test invalid search_type falls back to keyword behavior."""
        invalid = await client.post(
            "/api/search", json={"query": "test", "search_type": "invalid_type"}
        )
        keyword = await client.post(
            "/api/search", json={"query": "test", "search_type": "keyword"}
        )

        assert invalid.status_code == 200
        assert invalid.json() == keyword.json()


class TestSearchContracts:
    """Foundational contract tests for search request validation."""

    def test_search_request_accepts_date_sort_fields(self):
        """Search request model should accept the new date sort values."""
        request = SearchRequest(query="Python", sort_by="updated_date", order="asc")

        assert request.sort_by == "updated_date"
        assert request.order == "asc"

    def test_search_request_rejects_invalid_sort_field(self):
        """Search request model should reject unknown sort fields."""
        with pytest.raises(ValidationError):
            SearchRequest(query="Python", sort_by="unexpected")
