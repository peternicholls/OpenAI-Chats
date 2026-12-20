"""Unit tests for full-text search functionality (SCH-001 through SCH-008).

Tests keyword search, phrase matching, date filtering, result previews,
and performance characteristics.
"""

import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

from chatgpt_archive import db
from chatgpt_archive.search import (
    InvalidQueryError,
    SearchResults,
    _vec_semantic_search,
    execute_search,
    get_calendar_period_summary,
    get_conversations_for_date,
    get_unknown_date_group,
    sanitize_query,
)


def test_vector_candidate_limit_uses_similarity_before_date_resort():
    class FixtureConnection:
        def execute(self, sql, params):
            assert params
            if "FROM vec_messages" in sql:
                rows = [(11, 0.1), (21, 0.3), (12, 0.6)]
            else:
                # Metadata comes back in arbitrary order; two messages belong to the same chat.
                rows = [
                    (1, "near", "Near", 10, "less relevant", 12, 40),
                    (2, "far", "Far", 20, "other chat", 21, 30),
                    (1, "near", "Near", 10, "best message", 11, 40),
                ]
            from types import SimpleNamespace

            return SimpleNamespace(fetchall=lambda: rows)

    result = _vec_semantic_search(FixtureConnection(), b"vector", "topic", None, None, 1)
    assert [(row.openai_id, row.preview, row.update_time) for row in result.results] == [
        ("near", "best message", 40)
    ]


@pytest.mark.parametrize("bounds,total", [
    ({"range_start": "2023-11-14"}, 1),
    ({"range_end": "2023-11-14"}, 1),
    ({"range_start": "2023-11-14", "range_end": "2023-11-14"}, 1),
    ({"range_start": "2023-11-15"}, 0),
    ({"range_end": "2023-11-13"}, 0),
])
def test_day_range_before_pagination(search_db, bounds, total):
    # The fixture's Nov 14 22:13 UTC conversation is on Nov 14 in Los Angeles.
    args = (search_db, "2023-11-14", "America/Los_Angeles")
    first = get_conversations_for_date(*args, limit=1, **bounds)
    assert first["total"] == len(first["items"]) == total
    page = get_conversations_for_date(*args, limit=1, offset=1, **bounds)
    assert page["total"] == total
    assert not page["items"]


def test_range_includes_full_23_hour_local_day(search_db):
    def stamp(iso: str) -> float:
        return datetime.fromisoformat(iso).timestamp()

    search_db.executemany(
        "INSERT INTO conversations (openai_id, create_time) VALUES (?, ?)",
        [
            ("before", stamp("2024-03-10T07:59:59.999+00:00")),
            ("midnight", stamp("2024-03-10T08:00:00+00:00")),
            ("last-millisecond", stamp("2024-03-11T06:59:59.999+00:00")),
            ("after", stamp("2024-03-11T07:00:00+00:00")),
        ],
    )
    bounds = {"range_start": "2024-03-10", "range_end": "2024-03-10"}
    calendar = get_calendar_period_summary(search_db, "month", "2024-03-01", "America/Los_Angeles", **bounds)
    assert [(day["date"], day["conversation_count"]) for day in calendar["days"] if day["has_conversations"]] == [
        ("2024-03-10", 2)
    ]
    for offset, expected in enumerate(("last-millisecond", "midnight")):
        page = get_conversations_for_date(search_db, "2024-03-10", "America/Los_Angeles", limit=1, offset=offset, **bounds)
        assert page["total"] == 2
        assert [item["openai_id"] for item in page["items"]] == [expected]


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def search_db(tmp_path: Path) -> sqlite3.Connection:
    """Create a populated in-memory database for search tests."""
    db_path = tmp_path / "search_test.db"
    conn = db.init_db(db_path)

    # Insert test conversations
    conversations = [
        ("conv-search-001", "Python Programming Discussion", 1700000000.0, 1700001000.0),
        ("conv-search-002", "Machine Learning Basics", 1700100000.0, 1700101000.0),
        ("conv-search-003", "JavaScript and TypeScript", 1700200000.0, 1700201000.0),
    ]

    for openai_id, title, create_time, update_time in conversations:
        cursor = conn.execute(
            "INSERT INTO conversations (openai_id, title, create_time, update_time) VALUES (?, ?, ?, ?)",
            (openai_id, title, create_time, update_time),
        )
        conv_db_id = cursor.lastrowid

        # Insert messages
        if "Python" in title:
            messages = [
                ("user", "How do I use Python decorators?", create_time),
                ("assistant", "Python decorators are functions that modify other functions.", create_time + 60),
                ("user", "Can you show me an example decorator?", create_time + 120),
                ("assistant", "Sure! Here is a simple timer decorator.", create_time + 180),
            ]
        elif "Machine Learning" in title:
            messages = [
                ("user", "What is machine learning?", create_time),
                ("assistant", "Machine learning is a subset of artificial intelligence.", create_time + 60),
                ("user", "What are neural networks?", create_time + 120),
                ("assistant", "Neural networks are computational models inspired by brain structure.", create_time + 180),
            ]
        else:
            messages = [
                ("user", "What is TypeScript?", create_time),
                ("assistant", "TypeScript is a typed superset of JavaScript.", create_time + 60),
            ]

        for role, content, msg_time in messages:
            conn.execute(
                """
                INSERT INTO messages (conversation_id, openai_id, author_role, content, create_time)
                VALUES (?, ?, ?, ?, ?)
                """,
                (conv_db_id, f"msg-{openai_id}-{role}", role, content, msg_time),
            )

    conn.commit()
    return conn


# ---------------------------------------------------------------------------
# SCH-001: Basic FTS search
# ---------------------------------------------------------------------------


class TestBasicSearch:
    """Tests for basic full-text search functionality (SCH-001)."""

    def test_fts_search_basic(self, search_db: sqlite3.Connection):
        """SCH-001: Basic keyword search returns relevant results."""
        results = execute_search(search_db, "Python")

        assert isinstance(results, SearchResults)
        assert results.total_results >= 1
        found_ids = {r.openai_id for r in results.results}
        assert "conv-search-001" in found_ids

    def test_fts_search_returns_search_results_type(self, search_db: sqlite3.Connection):
        """SCH-001: Search returns SearchResults instance."""
        results = execute_search(search_db, "machine learning")

        assert isinstance(results, SearchResults)
        assert results.query == "machine learning"

    def test_fts_search_case_insensitive(self, search_db: sqlite3.Connection):
        """SCH-001: Search is case-insensitive."""
        results_lower = execute_search(search_db, "python")
        results_upper = execute_search(search_db, "PYTHON")

        assert results_lower.total_results == results_upper.total_results


# ---------------------------------------------------------------------------
# SCH-002: Phrase search
# ---------------------------------------------------------------------------


class TestPhraseSearch:
    """Tests for phrase search functionality (SCH-002)."""

    def test_fts_search_phrase(self, search_db: sqlite3.Connection):
        """SCH-002: Phrase search returns conversations with matching phrases."""
        results = execute_search(search_db, "machine learning")

        assert results.total_results >= 1
        found_ids = {r.openai_id for r in results.results}
        assert "conv-search-002" in found_ids

    def test_fts_search_multi_word(self, search_db: sqlite3.Connection):
        """SCH-002: Multi-word search returns relevant results."""
        results = execute_search(search_db, "neural networks")

        assert results.total_results >= 1


# ---------------------------------------------------------------------------
# SCH-003: No results
# ---------------------------------------------------------------------------


class TestNoResultsSearch:
    """Tests for search returning no results (SCH-003)."""

    def test_fts_search_no_results(self, search_db: sqlite3.Connection):
        """SCH-003: Search for non-existent term returns empty results."""
        results = execute_search(search_db, "xyznonexistentterm12345")

        assert results.total_results == 0
        assert results.results == []

    def test_fts_search_no_results_preserves_query(self, search_db: sqlite3.Connection):
        """SCH-003: Even empty results preserve the query string."""
        results = execute_search(search_db, "xyznonexistentterm12345")

        assert results.query == "xyznonexistentterm12345"


# ---------------------------------------------------------------------------
# SCH-004: Special characters in search
# ---------------------------------------------------------------------------


class TestSpecialCharsSearch:
    """Tests for special character handling in search (SCH-004)."""

    def test_fts_search_special_chars(self, search_db: sqlite3.Connection):
        """SCH-004: Search handles special characters without error."""
        # These should not raise exceptions
        special_queries = [
            "python (decorator)",
            "machine:learning",
            "neural+networks",
        ]

        for query in special_queries:
            results = execute_search(search_db, query)
            assert isinstance(results, SearchResults)

    def test_sanitize_query_strips_fts5_specials(self):
        """SCH-004: Query sanitizer handles FTS5 special characters."""
        sanitized = sanitize_query("python (test)")
        assert "(" not in sanitized
        assert ")" not in sanitized

    def test_sanitize_query_rejects_empty(self):
        """SCH-004: Empty queries raise InvalidQueryError."""
        with pytest.raises(InvalidQueryError):
            sanitize_query("")

    def test_sanitize_query_rejects_whitespace_only(self):
        """SCH-004: Whitespace-only queries raise InvalidQueryError."""
        with pytest.raises(InvalidQueryError):
            sanitize_query("   ")


# ---------------------------------------------------------------------------
# SCH-005: Date range filtering
# ---------------------------------------------------------------------------


class TestDateFilterSearch:
    """Tests for date-filtered search (SCH-005)."""

    def test_search_with_date_filter_from(self, search_db: sqlite3.Connection):
        """SCH-005: from_date filter excludes older conversations."""
        # conv-search-001 is at 2023-11-14, conv-search-003 is at 2023-11-16
        # Filter from 2023-11-15 should exclude conv-search-001
        results = execute_search(search_db, "Python OR machine OR TypeScript", from_date="2023-11-15")

        found_ids = {r.openai_id for r in results.results}
        # Conv-001 (2023-11-14) should be filtered out
        assert "conv-search-001" not in found_ids

    def test_search_with_date_filter_to(self, search_db: sqlite3.Connection):
        """SCH-005: to_date filter excludes newer conversations."""
        results = execute_search(search_db, "Python OR machine OR TypeScript", to_date="2023-11-15")

        found_ids = {r.openai_id for r in results.results}
        # Conv-003 (2023-11-16) should be filtered out
        assert "conv-search-003" not in found_ids

    def test_search_with_invalid_date_raises(self, search_db: sqlite3.Connection):
        """SCH-005: Invalid date format raises InvalidQueryError."""
        with pytest.raises((InvalidQueryError, ValueError)):
            execute_search(search_db, "Python", from_date="not-a-date")


# ---------------------------------------------------------------------------
# SCH-006: Result preview/snippet
# ---------------------------------------------------------------------------


class TestSearchResultPreview:
    """Tests for result preview snippet generation (SCH-006)."""

    def test_search_result_preview(self, search_db: sqlite3.Connection):
        """SCH-006: Search results include a non-empty preview snippet."""
        results = execute_search(search_db, "Python")

        for result in results.results:
            assert isinstance(result.preview, str)
            assert len(result.preview) > 0

    def test_search_result_preview_contains_context(self, search_db: sqlite3.Connection):
        """SCH-006: Preview snippet includes content related to the search term."""
        results = execute_search(search_db, "decorators")

        assert results.total_results >= 1
        # At least one preview should contain related content
        previews = " ".join(r.preview for r in results.results)
        assert "decorator" in previews.lower() or "python" in previews.lower()


# ---------------------------------------------------------------------------
# SCH-007: Match count
# ---------------------------------------------------------------------------


class TestMatchCount:
    """Tests for per-conversation match count (SCH-007)."""

    def test_search_match_count(self, search_db: sqlite3.Connection):
        """SCH-007: Each result reports the number of matching messages."""
        results = execute_search(search_db, "Python")

        for result in results.results:
            assert isinstance(result.match_count, int)
            assert result.match_count >= 1

    def test_search_match_count_positive(self, search_db: sqlite3.Connection):
        """SCH-007: Match count is always positive for returned results."""
        results = execute_search(search_db, "machine learning")

        for result in results.results:
            assert result.match_count > 0


# ---------------------------------------------------------------------------
# SCH-008: Search performance
# ---------------------------------------------------------------------------


class TestSearchPerformance:
    """Tests for search performance (SCH-008)."""

    def test_search_performance(self, search_db: sqlite3.Connection):
        """SCH-008: Search completes within 500ms."""
        start = time.perf_counter()
        results = execute_search(search_db, "Python")
        duration = time.perf_counter() - start

        assert duration < 0.5, f"Search took {duration:.3f}s, expected <0.5s"
        assert isinstance(results, SearchResults)

    def test_search_with_limit(self, search_db: sqlite3.Connection):
        """SCH-008: Search limit parameter controls result count."""
        results = execute_search(search_db, "Python OR machine OR TypeScript", limit=1)

        assert len(results.results) <= 1


class TestDateBrowseHelpers:
    """Shared-library tests for browse-by-date query helpers."""

    def test_calendar_summary_uses_viewer_timezone_for_bucketing(
        self, search_db: sqlite3.Connection
    ):
        """A UTC timestamp near midnight should bucket by the viewer local day."""
        cursor = search_db.execute(
            "INSERT INTO conversations (openai_id, title, create_time, update_time) VALUES (?, ?, ?, ?)",
            (
                "conv-search-004",
                "Timezone Boundary Conversation",
                1704094200.0,
                1704094200.0,
            ),
        )
        conv_id = cursor.lastrowid
        search_db.execute(
            "INSERT INTO messages (conversation_id, openai_id, author_role, content, create_time) VALUES (?, ?, ?, ?, ?)",
            (conv_id, "msg-conv-search-004", "user", "Midnight boundary", 1704094200.0),
        )
        search_db.commit()

        summary = get_calendar_period_summary(
            search_db,
            period_unit="month",
            period_start="2023-12-01",
            timezone_name="America/Los_Angeles",
        )

        day_lookup = {day["date"]: day["conversation_count"] for day in summary["days"]}
        assert day_lookup["2023-12-31"] >= 1

    def test_search_updated_date_ordering(self, search_db: sqlite3.Connection):
        """Updated-date ordering should respect update_time instead of create_time."""
        search_db.execute(
            "UPDATE conversations SET update_time = ? WHERE openai_id = ?",
            (1700300000.0, "conv-search-001"),
        )
        search_db.commit()

        results = execute_search(
            search_db,
            "Python OR machine OR TypeScript",
            sort_by="updated_date",
            order="desc",
        )

        assert results.results[0].openai_id == "conv-search-001"
        initiated = execute_search(
            search_db, "Python OR machine OR TypeScript", sort_by="initiated_date"
        )
        assert initiated.results[-1].openai_id == "conv-search-001"

    def test_unknown_date_group_excludes_dated_conversations(
        self, search_db: sqlite3.Connection
    ):
        """Conversations with missing create_time belong only to the unknown-date group."""
        cursor = search_db.execute(
            "INSERT INTO conversations (openai_id, title, create_time, update_time) VALUES (?, ?, ?, ?)",
            ("conv-search-unknown", "Unknown Date Conversation", None, 1700400000.0),
        )
        conv_id = cursor.lastrowid
        search_db.execute(
            "INSERT INTO messages (conversation_id, openai_id, author_role, content, create_time) VALUES (?, ?, ?, ?, ?)",
            (conv_id, "msg-conv-search-unknown", "user", "Unknown created date", 1700400000.0),
        )
        search_db.commit()

        unknown_group = get_unknown_date_group(search_db, limit=20, offset=0)
        summary = get_calendar_period_summary(
            search_db,
            period_unit="month",
            period_start="2023-11-01",
            timezone_name="UTC",
        )

        unknown_ids = [row["openai_id"] for row in unknown_group["items"]]
        dated_counts = sum(day["conversation_count"] for day in summary["days"])

        assert "conv-search-unknown" in unknown_ids
        assert summary["unknown_date_count"] == 1
        assert dated_counts == 3

    def test_day_detail_pagination_is_deterministic(self, search_db: sqlite3.Connection):
        """Paging through a selected day should yield a stable, non-overlapping order."""
        extras = [
            ("conv-search-004b", "Same Day B", 1700000300.0, 1700000310.0),
            ("conv-search-004a", "Same Day A", 1700000300.0, 1700000310.0),
        ]
        for openai_id, title, create_time, update_time in extras:
            cursor = search_db.execute(
                "INSERT INTO conversations (openai_id, title, create_time, update_time) VALUES (?, ?, ?, ?)",
                (openai_id, title, create_time, update_time),
            )
            conv_id = cursor.lastrowid
            search_db.execute(
                "INSERT INTO messages (conversation_id, openai_id, author_role, content, create_time) VALUES (?, ?, ?, ?, ?)",
                (conv_id, f"msg-{openai_id}", "user", title, create_time),
            )
        search_db.commit()

        page_one = get_conversations_for_date(
            search_db,
            selected_date="2023-11-14",
            timezone_name="UTC",
            limit=2,
            offset=0,
        )
        page_two = get_conversations_for_date(
            search_db,
            selected_date="2023-11-14",
            timezone_name="UTC",
            limit=2,
            offset=2,
        )

        page_one_ids = [row["openai_id"] for row in page_one["items"]]
        page_two_ids = [row["openai_id"] for row in page_two["items"]]

        assert page_one["total"] == 3
        assert page_one_ids == ["conv-search-004a", "conv-search-004b"]
        assert page_two_ids == ["conv-search-001"]

    def test_calendar_and_day_agree_on_spring_forward_boundaries(self, search_db):
        search_db.executemany(
            "INSERT INTO conversations (openai_id, create_time) VALUES (?, ?)",
            [
                (name, datetime.fromisoformat(stamp).replace(tzinfo=timezone.utc).timestamp())
                for name, stamp in [
                    ("previous", "2024-03-10T07:59:59"),
                    ("start", "2024-03-10T08:00:00"),
                    ("end", "2024-03-11T06:59:59"),
                    ("next", "2024-03-11T07:00:00"),
                ]
            ],
        )
        zone = "America/Los_Angeles"
        calendar = get_calendar_period_summary(search_db, "week", "2024-03-09", zone)
        assert [day["conversation_count"] for day in calendar["days"][:3]] == [1, 2, 1]
        day = get_conversations_for_date(search_db, "2024-03-10", zone)
        assert [item["openai_id"] for item in day["items"]] == ["end", "start"]

    def test_unknown_date_pagination_with_ties_null_updates_and_empty_page(self, search_db):
        search_db.executemany(
            "INSERT INTO conversations (openai_id, update_time) VALUES (?, ?)",
            [("unknown-b", 1700000000.0), ("unknown-a", 1700000000.0), ("unknown-null", None)],
        )
        pages = [get_unknown_date_group(search_db, limit=1, offset=i) for i in range(4)]
        assert [(page["total"], page["offset"], page["limit"]) for page in pages] == [
            (3, i, 1) for i in range(4)
        ]
        assert [[item["openai_id"] for item in page["items"]] for page in pages] == [
            ["unknown-a"], ["unknown-b"], ["unknown-null"], [],
        ]

    @pytest.mark.parametrize("limit, offset", [(0, 0), (-1, 0), (1, -1)])
    def test_date_browse_rejects_invalid_pagination(self, search_db, limit, offset):
        with pytest.raises(InvalidQueryError, match="limit|offset"):
            get_conversations_for_date(search_db, "2023-11-14", "UTC", limit, offset)
        with pytest.raises(InvalidQueryError, match="limit|offset"):
            get_unknown_date_group(search_db, limit, offset)


def test_full_stops_in_plain_keyword_search(search_db):
    from chatgpt_archive.search import execute_hybrid_search

    search_db.execute(
        "UPDATE messages SET content = 'dot. alpha beta config.json env.OR.example' WHERE id = 1"
    )
    search_db.execute(
        "UPDATE messages SET content = 'config example json' WHERE id = 5"
    )
    search_db.execute(
        "UPDATE messages SET content = 'config json' WHERE id = 9"
    )

    expected = ["conv-search-001"]
    cases = {
        "dot": expected,
        "dot.": expected,
        "dot .": expected,
        "alpha. beta.": expected,
        "config.json": ["conv-search-001", "conv-search-003"],
        "env.OR.example": expected,
        "OR.": expected,
        '"alpha beta"': expected,
        "dot AND (alpha OR missing)": expected,
        "NEAR(alpha beta, 0)": expected,
        "al*": expected,
    }
    for query, ids in cases.items():
        result = execute_search(search_db, query)
        assert result.query == query
        assert sorted(match.openai_id for match in result.results) == ids, query

    with pytest.raises(InvalidQueryError, match="no valid search terms"):
        execute_search(search_db, " . ... ")

    result = execute_hybrid_search(
        search_db, "dot.", semantic_results=SearchResults(query="dot.", total_results=0)
    )
    assert [match.openai_id for match in result.results] == expected
