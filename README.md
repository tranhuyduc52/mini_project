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
python src/main.py
```

The pipeline will:

1. Fetch the latest articles from the Zendesk API.
2. Convert new or updated articles to Markdown.
3. Compare against `state.json`.
4. Upload only changed Markdown files to the OpenAI Vector Store.
5. Generate `last_run.json` containing the synchronization summary.

---

## Chunking Strategy
At first, i tried to split articles into multiple chunks based on heading markdown, but later i realized that i still have to check for updated
article and new article that are uploaded from to the platform -> hard to delete the old chunks and add new one. So i decide to use the following strategy:

Markdown files are uploaded directly to the OpenAI Vector Store.

Instead of manually splitting documents, this project relies on OpenAI File Search's built-in parsing, chunking, and embedding pipeline. This keeps one uploaded file per article and greatly simplifies incremental updates.

---

## Daily Job Logs
I don't have budget to deploy on DigitalOcean, however i'll demo the cronjob feature in my video.

Daily execution logs and synchronization statistics are available in:

```text
src/last_run.json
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
I don't have budget to demo on openAI platform so i use google AI studio instead

![Ảnh demo tính năng](img/ai_chat.png)
