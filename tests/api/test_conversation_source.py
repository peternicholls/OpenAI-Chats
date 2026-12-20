import shutil
from pathlib import Path

import pytest

from api.services import archive_service
from chatgpt_archive.importer import refresh_archive

FIXTURES = Path(__file__).parents[1] / "fixtures" / "export_fidelity"


@pytest.mark.asyncio
async def test_selected_path_and_historical_branches_use_requested_revision(
    client, tmp_path
):
    database = archive_service.get_db_path()
    refresh_archive(FIXTURES / "split", database)
    url = "/api/conversations/branch-demo"
    response = await client.get(url)
    assert response.status_code == 200
    assert [message["id"] for message in response.json()["messages"]] == [
        "question",
        "answer",
    ]
    source = (await client.get(f"{url}/source")).json()
    assert source["selected_node_ids"] == ["root", "question", "answer"]
    assert {node["id"]: node["on_selected_path"] for node in source["nodes"]}[
        "alternate"
    ] is False
    assert source["diagnostics"] == []

    changed = tmp_path / "changed"
    changed.mkdir()
    shutil.copyfile(FIXTURES / "history/revision.json", changed / "conversations.json")
    refresh_archive(changed, database)
    normal = (await client.get(url)).json()
    assert [message["content"] for message in normal["messages"]] == [
        "Revised question body",
        "New follow-up",
    ]
    assert len((await client.get(f"{url}/source")).json()["revisions"]) == 2
    revision = source["revision"]
    alternate = (
        await client.get(f"{url}/source/nodes/alternate", params={"revision": revision})
    ).json()
    assert alternate["node"]["parent_id"] == "question"
    assert alternate["message"]["parts"] == [
        {"kind": "text", "text": "An alternate answer"}
    ]
    question = (
        await client.get(f"{url}/source/nodes/question", params={"revision": revision})
    ).json()["message"]
    assert [part["kind"] for part in question["parts"]] == [
        "text",
        "image",
        "unknown",
        "audio",
    ]
    assert question["parts"][2]["source_value"]["body"] == {"sample": True}
    assert question["attachments"][0]["source_id"] == "file_demo"
    root = (
        await client.get(f"{url}/source/nodes/root", params={"revision": revision})
    ).json()
    assert root["message"] is None
    assert (
        await client.get(f"{url}/source/nodes/root", params={"revision": "wrong"})
    ).status_code == 404


@pytest.mark.asyncio
async def test_typed_file_original_name_availability_and_citation(client):
    refresh_archive(FIXTURES / "split", archive_service.get_db_path())
    response = await client.get("/api/conversations/branch-demo")
    question = response.json()["messages"][0]
    image, missing = question["attachments"]
    assert image["state"] == "available"
    assert image["original_name"] == "Sample image.png"
    assert image["mime_type"] == "image/png"
    assert (
        missing["state"] == "missing" and missing["url"] is None and missing["reason"]
    )
    assert question["citations"] == [
        {
            "source_type": "webpage",
            "label": "Synthetic citation",
            "url": "https://example.com/source",
            "state": "available",
        }
    ]
    response = await client.get(image["url"])
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content == (FIXTURES / "split/file_demo.dat").read_bytes()
