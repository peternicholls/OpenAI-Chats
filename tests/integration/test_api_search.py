"""Integration tests for the search API endpoint (T224-T227)."""

import pytest


class TestSearchKeyword:
    """API-SCH-001: test_search_keyword."""

    @pytest.mark.asyncio
    async def test_search_keyword(self, client):
        """Keyword search returns matching conversations."""
        response = await client.post(
            "/api/search",
            json={"query": "Python", "search_type": "keyword"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        # conv-002-test has "Python" in its messages
        assert data["total"] >= 1


class TestSearchEmptyQuery:
    """API-SCH-002: test_search_empty_query."""

    @pytest.mark.asyncio
    async def test_search_empty_query(self, client):
        """Empty search query returns a validation error."""
        response = await client.post(
            "/api/search",
            json={"query": "", "search_type": "keyword"},
        )

        # Should return 422 (validation) or 400 (bad request)
        assert response.status_code in (400, 422)


class TestSearchDateFilter:
    """API-SCH-003: test_search_date_filter."""

    @pytest.mark.asyncio
    async def test_search_date_filter(self, client):
        """Date-filtered search narrows results by time range."""
        # conv-001-test has create_time=1700000000 (2023-11-14)
        # Use a narrow window that only includes the first conversation
        response = await client.post(
            "/api/search",
            json={
                "query": "Hello",
                "search_type": "keyword",
                "from_date": "2023-11-14",
                "to_date": "2023-11-15",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data["items"], list)


class TestSearchLimit:
    """API-SCH-004: test_search_limit."""

    @pytest.mark.asyncio
    async def test_search_limit(self, client):
        """Search respects the limit parameter."""
        response = await client.post(
            "/api/search",
            json={"query": "the", "search_type": "keyword", "limit": 1},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) <= 1


class TestSearchDateSortContracts:
    """API-SCH-005: explicit date sort support in search."""

    @pytest.mark.asyncio
    async def test_search_accepts_updated_date_sort(self, client):
        """Search accepts updated-date ordering without rejecting the request."""
        response = await client.post(
            "/api/search",
            json={"query": "Python", "sort_by": "updated_date", "order": "desc"},
        )

        assert response.status_code == 200
        data = response.json()
        assert all("update_time" in item for item in data["items"])


async def test_full_stops_preserve_keyword_search_results(client):
    params = {
        "from_date": "2023-11-15",
        "sort_by": "updated_date",
        "order": "asc",
        "limit": 1,
    }
    plain = await client.post("/api/search", json={**params, "query": "Python"})
    dotted = await client.post("/api/search", json={**params, "query": "Python."})
    assert plain.status_code == dotted.status_code == 200
    assert [item["conversation_id"] for item in plain.json()["items"]] == ["conv-002-test"]
    assert [item["conversation_id"] for item in dotted.json()["items"]] == ["conv-002-test"]
    assert dotted.json()["limit"] == 1

    empty = await client.post("/api/search", json={"query": "..."})
    assert empty.status_code == 400
    assert empty.json()["detail"] == "Search query contains no valid search terms"


async def test_keyword_date_sort_keeps_full_total_across_pages(client):
    for order in ("asc", "desc"):
        first = await client.post("/api/search", json={
            "query": "Python OR hello", "sort_by": "initiated_date", "order": order, "limit": 1,
        })
        second = await client.post("/api/search", json={
            "query": "Python OR hello", "sort_by": "initiated_date", "order": order, "limit": 1, "offset": 1,
        })
        assert first.status_code == second.status_code == 200
        page_one, page_two = first.json(), second.json()
        assert page_one["total"] == page_two["total"] >= 2
        x, y = page_one["items"][0]["create_time"], page_two["items"][0]["create_time"]
        assert (x < y) if order == "asc" else (x > y)


async def test_semantic_search_receives_raw_dotted_query(client, monkeypatch):
    from api.services import archive_service
    from chatgpt_archive.search import SearchResults

    def semantic_search(conn, query, **kwargs):
        assert query == "Python."
        return SearchResults(query=query, total_results=0)

    monkeypatch.setattr(archive_service.settings_service, "get_setting", lambda _: "openai")
    monkeypatch.setattr(archive_service.search_module, "execute_semantic_search", semantic_search)
    response = await client.post(
        "/api/search", json={"query": "Python.", "search_type": "semantic"}
    )
    assert response.status_code == 200
    assert response.json()["items"] == []


@pytest.mark.asyncio
async def test_keyword_fixture_ids(client, env_with_test_db):
    from tests.dotted_fixture import seed_keywords

    for query, expected in seed_keywords(env_with_test_db).items():
        response = await client.post("/api/search", json={"query": query})
        assert response.status_code == 200, response.text
        assert sorted(item["conversation_id"] for item in response.json()["items"]) == expected, query
