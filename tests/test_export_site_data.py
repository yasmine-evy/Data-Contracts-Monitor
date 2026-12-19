import json

from warehouse.ingest import ingest_jsonl
from web.export_site_data import export_site_data


def test_export_site_data(tmp_path):
    item = {"id": "1", "source_type": "rss", "source_name": "Blog", "tool": None,
            "title": "Gable news", "url": "https://example.test/1",
            "published_at": "2026-01-01T00:00:00Z", "collected_at": "2026-01-01T00:00:00Z",
            "author": None, "text": "x" * 1000, "extra": {}}
    cleaned = tmp_path / "cleaned.jsonl"
    cleaned.write_text(json.dumps(item) + "\n", encoding="utf-8")
    classified = tmp_path / "classified.jsonl"
    classified.write_text(json.dumps({**item, "category": "Newsletter", "tool": "Gable"}) + "\n", encoding="utf-8")
    db = tmp_path / "test.db"
    ingest_jsonl(cleaned, db)

    out = tmp_path / "site_data.json"
    data = export_site_data(db, classified, out)

    assert len(data["items"]) == 1
    assert data["items"][0]["category"] == "Newsletter"
    assert data["items"][0]["tool"] == "Gable"
    assert len(data["items"][0]["text"]) == 400
    assert json.loads(out.read_text(encoding="utf-8"))["alerts"] == []
