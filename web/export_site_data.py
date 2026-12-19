"""Exporte les données de la base SQLite vers un fichier JSON lu par le site web.

Pourquoi ? Un site web ne peut pas lire une base SQLite directement.
Ce script fait le pont : base de données  ->  docs/data/site_data.json  ->  site.

Utilisation (depuis la racine du projet) :
    python -m web.export_site_data
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from warehouse.db import DEFAULT_DB_PATH, get_connection, init_db

DEFAULT_CLASSIFIED = Path("data/classified/classified_items.jsonl")
DEFAULT_OUTPUT = Path("docs/data/site_data.json")
MAX_TEXT = 400  # on garde seulement le début du texte pour garder un petit fichier


def load_classification(path):
    """Lit classified_items.jsonl et renvoie {id: (catégorie, outil)}."""
    result = {}
    path = Path(path)
    if not path.exists():
        return result
    with open(path, "r", encoding="utf-8-sig") as file:
        for line in file:
            if line.strip():
                record = json.loads(line)
                result[record["id"]] = (record.get("category"), record.get("tool"))
    return result


def export_site_data(db_path=DEFAULT_DB_PATH, classified_path=DEFAULT_CLASSIFIED,
                     output_path=DEFAULT_OUTPUT):
    """Construit le fichier JSON du site et renvoie son contenu."""
    init_db(db_path)
    classification = load_classification(classified_path)

    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT id, source_type, source_name, tool, title, url, published_at, author, text "
            "FROM items ORDER BY published_at DESC"
        ).fetchall()
        alert_rows = conn.execute(
            "SELECT l.triggered_at, r.name AS rule_name, i.title, i.url, i.tool "
            "FROM alerts_log l "
            "JOIN alert_rules r ON r.id = l.rule_id "
            "LEFT JOIN items i ON i.id = l.item_id "
            "ORDER BY l.triggered_at DESC LIMIT 20"
        ).fetchall()

    items = []
    for row in rows:
        category, tool = classification.get(row["id"], (None, None))
        items.append({
            "id": row["id"],
            "source_type": row["source_type"],
            "source_name": row["source_name"],
            "tool": row["tool"] or tool,   # outil de la base, sinon celui trouvé par le trieur
            "category": category or "Autre",
            "title": row["title"],
            "url": row["url"],
            "published_at": row["published_at"],
            "author": row["author"],
            "text": (row["text"] or "")[:MAX_TEXT],
        })

    data = {
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "items": items,
        "alerts": [dict(row) for row in alert_rows],
    }

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data


def main():
    parser = argparse.ArgumentParser(description="Exporte la base vers le JSON du site web.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--classified", type=Path, default=DEFAULT_CLASSIFIED)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    data = export_site_data(args.db, args.classified, args.out)
    print(f"{len(data['items'])} articles et {len(data['alerts'])} alertes exportés vers {args.out}")


if __name__ == "__main__":
    main()
