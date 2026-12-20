import pytest

from api.services import archive_service
from chatgpt_archive.importer import refresh_archive


@pytest.mark.asyncio
async def test_paginated_corpus_views_deny_account_and_raw_member_access(
    client, tmp_path
):
    source = tmp_path / "source"
    source.mkdir()
    (source / "conversations.json").write_text(
        '[{"id":"source-chat","title":"Example"}]'
    )
    (source / "user.json").write_text('{"email":"privateuniqueterm@example.com"}')
    (source / "shared_conversations.json").write_text(
        '[{"id":"one","title":"First","email":"privateuniqueterm@example.com"},{"id":"two","title":"Second"}]'
    )
    refresh_archive(source, archive_service.get_db_path())
    url = "/api/archive/records"
    first = await client.get(url, params={"corpus": "shared_conversations", "limit": 1})
    assert first.status_code == 200
    assert "privateuniqueterm" not in first.text
    assert first.json()["records"][0]["source_id"] == "one"
    second = await client.get(
        url,
        params={
            "corpus": "shared_conversations",
            "cursor": first.json()["next_cursor"],
        },
    )
    assert second.json()["records"][0]["source_id"] == "two"
    assert second.json()["next_cursor"] is None
    for corpus in ("user", "account", "raw", "unknown"):
        assert (await client.get(url, params={"corpus": corpus})).status_code == 403
    assert (
        await client.post("/api/search", json={"query": "privateuniqueterm"})
    ).json()["items"] == []
