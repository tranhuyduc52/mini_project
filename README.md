# OptiSigns Knowledge Base Sync

## Overview

This project builds an automated ingestion pipeline for the OptiSigns Help Center.

Features:

* Scrapes articles from the OptiSigns Zendesk Help Center.
* Converts HTML articles into clean Markdown.
* Uploads Markdown files to an OpenAI Vector Store via API.
* Runs as a scheduled daily sync job.
* Detects added, updated, and removed articles using SHA-256 content hashes.
* Uploads only changed articles (delta synchronization).

---

## Setup

1. Clone the repository.

2. Create a virtual environment.

```bash
python -m venv .venv
```

3. Install dependencies.

```bash
pip install -r requirements.txt
```

4. Create a `.env` file (or copy `.env.example`) and configure:

```text
API_KEY=your_openai_api_key
```

---

## Run locally

Execute one sync cycle:

```bash
python app/main.py
```

The pipeline will:

1. Fetch the latest articles from the Zendesk API.
2. Convert new or updated articles to Markdown.
3. Compare against `state.json`.
4. Upload only changed Markdown files to the OpenAI Vector Store.
5. Generate `last_run.json` containing the synchronization summary.

---

## Chunking Strategy

Markdown files are uploaded directly to the OpenAI Vector Store.

Instead of manually splitting documents, this project relies on OpenAI File Search's built-in parsing, chunking, and embedding pipeline. This keeps one uploaded file per article and greatly simplifies incremental updates.

---

## Daily Job Logs

Daily execution logs and synchronization statistics are available in:

```text
last_run.json
```

Example summary:

```json
{
  "added": 2,
  "updated": 1,
  "skipped": 483,
  "removed": 0,
  "failed": 0
}
```

---

## Assistant Screenshot

Include a screenshot showing the assistant answering:

> **How do I add a YouTube video?**

The response should include citations referencing the uploaded OptiSigns documentation.
