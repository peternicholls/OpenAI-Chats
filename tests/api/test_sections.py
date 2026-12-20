"""Read-only export section integration checks."""
import json

import pytest


@pytest.fixture
def export(tmp_path, monkeypatch):
    root = tmp_path / "selected"
    root.mkdir()
    monkeypatch.setenv("CHATGPT_ARCHIVE_DIR", str(root))
    files = {
        "codex.json": '[{"id":"demo","title":"Task","turns":[]}]',
        "Finance/Charge History.csv": "id,currency,status,amount_captured,amount_refunded\na,GBP,succeeded,120,0\n",
        "Financial/Payments Invoices.csv": "id,currency,status,amount_paid,tax\nb,GBP,paid,120,20\n",
        "Finance/Invoice Items.csv": "id,currency,amount\nc,GBP,100\n",
        "example.html": "<script>alert(1)</script>",
        "file-a1.html": "<script>alert(1)</script>",
        "user.json": '{"email":"private@example.com"}',
    }
    for name, contents in files.items():
        path = root / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(contents)
    outside = tmp_path / "private"
    outside.write_text("private")
    (root / "link").symlink_to(outside)
    (root / "hidden").write_text("unlisted")
    entries = [{"path": name, "size_bytes": 1} for name in [*files, "../private", "link", str(outside)]]
    (root / "export_manifest.json").write_text(json.dumps({"export_files": entries}))
    return root


@pytest.mark.asyncio
async def test_export_sections(client, export):
    assert (await client.get("/api/archive/codex")).json()[0]["title"] == "Task"
    tables = (await client.get("/api/archive/finance")).json()
    assert tables[0]["totals"]["GBP"]["amount_captured"] == "120"
    assert {table["label"]: table["rows"][0]["id"] for table in tables} == {
        "Charges": "a", "Invoices": "b", "Invoice items": "c",
    }
    response = await client.get("/api/archive/file", params={"name": "file-a1.html", "preview": True})
    assert response.headers["content-type"].startswith("text/plain")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert list((await client.get("/api/archive/files")).json()) == ["file-a1.html"]
    for name in ("../private", "link", "hidden", "user.json", "example.html", str(export.parent / "private")):
        assert (await client.get("/api/archive/file", params={"name": name})).status_code == 404


@pytest.mark.asyncio
async def test_archive_statistics(client):
    response = await client.get("/api/archive/statistics")
    assert response.status_code == 200
    assert (await client.get("/api/archive/statistics?year=1000")).json()["groups"] == []
