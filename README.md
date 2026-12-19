# Data-Contracts-Monitor

Automated monitoring (veille) tool that collects, filters, categorizes, and analyzes news, releases, and articles about data contracts, then serves trends, tool comparisons, and alerts through a searchable web dashboard.

## Project pipeline

This project follows five stages:

1. Collect — download raw releases, articles, and discussions.
2. Filter — remove duplicates and irrelevant items.
3. Categorize — assign topics and monitored tools.
4. Analyze — produce counts, trends, and summaries.
5. Deliver — show results in the dashboard and alerts.

## Current collection module

The collection stage gathers raw data from:

- GitHub release/tag Atom feeds
- RSS/Atom feeds
- Hacker News via the Algolia API
- arXiv via its public API

Collection documentation and commands: [collector/README.md](collector/README.md)

## Run the collector

```bash
pip install -r requirements.txt
python -m collector.run --source all --out data/raw
```

Raw JSONL files are written to `data/raw/`.

## Clean collected data

After collection, run the cleaning stage:

```bash
python -m cleaning.clean_data
```

The cleaner reads every JSONL file in `data/raw/`, removes duplicate or unusable records, removes HTML from titles and text, and writes the result to:

```text
data/cleaned/cleaned_items.jsonl
```

To run all project tests, including collection and cleaning tests:

```bash
python -m pytest -q
```

## Categorize collected data

Run the classifier after the cleaning stage:

```bash
python -m classifier.classify
```

The classifier reads `data/cleaned/cleaned_items.jsonl` and writes the categorized items to:

```text
data/classified/classified_items.jsonl
```

For each item, the classifier:

- adds a `category` field based on keywords in the title and text;
- detects the corresponding monitored tool in the `tool` field;
- gives extra weight to keywords found in the title;
- assigns a default category when no relevant topic is found.

The available categories are:

- `CI/CD`
- `Data Mesh`
- `Schema & Validation`
- `Data Quality`
- `Standards`
- `Nouvelles versions`
- `Newsletter`
- `Recherche`
- `Hors sujet`
- `Autre`

The six monitored tools are JSON Schema, Protobuf, OpenDataContract, Gable, Data Mesh Manager, and Schemathesis.

## Analyze categorized data

Run the analysis after the categorization stage:

```bash
python -m analysis.analyze
```

The analyzer reads `data/classified/classified_items.jsonl` and writes the analysis results to:

```text
data/analysis/analysis_results.json
```

The analysis includes:

- the total number of articles;
- counts by category, tool, and source;
- counts by day, week, and month;
- activity trends based on the latest two recorded days;
- category and tool trends based on the latest two recorded weeks;
- an automatic summary of the main category, tool, and source.

Run the analysis tests:

```bash
python -m pytest -q tests/test_analysis.py
```

## Store data and generate alerts

The warehouse and alerting stage stores the cleaned articles in SQLite and evaluates the configured monitoring rules.

Create or update the warehouse:

```bash
python -m warehouse.ingest --input data/cleaned/cleaned_items.jsonl
```

By default, the warehouse is stored in `data/warehouse.db`.

Run the alert rules in dry-run mode:

```bash
python -m alerts.runner
```

The alert runner is dry-run by default. Sending real email notifications requires a separate explicit option:

```bash
python -m alerts.runner --send
```

Run the warehouse and alert tests:

```bash
python -m pytest -q tests/test_warehouse_ingest.py tests/test_alerts.py
```

## Website

The website is a static page in `docs/` (HTML, CSS, JavaScript). It reads `docs/data/site_data.json`, which is exported from the SQLite database.

Full pipeline, in order:

```bash
python -m collector.run --source all --out data/raw
python -m cleaning.clean_data
python -m classifier.classify
python -m analysis.analyze
python -m warehouse.ingest --input data/cleaned/cleaned_items.jsonl
python -m alerts.runner
python -m web.export_site_data
```

Test the website data export:

```bash
python -m pytest -q tests/test_export_site_data.py
```

Open the site locally (a small local server is needed so the browser can read the JSON file):

```bash
cd docs
python -m http.server 8000
```

Then visit http://localhost:8000.

To put the site online: GitHub repository > Settings > Pages > Deploy from a branch > `main` / `/docs`.