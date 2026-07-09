from __future__ import annotations
import os
import shutil
import re
from pathlib import Path
from langchain_core.documents import Document
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)
from openai import OpenAI
from config import API_KEY

client = OpenAI(api_key=API_KEY)

BASE_DIR = Path(__file__).resolve().parent.parent
ARTICLES_DIR = BASE_DIR/"articles"
GENERATED_CHUNKS_DIR = BASE_DIR/"generated_chunks"
VECTOR_STORE_NAME = "OptiSigns Knowledge Base"

def load_markdown(file_path: Path) -> str:
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()

MAX_CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150

IMAGE_PATTERN = re.compile(
    r"!\[.*?]\(.*?\)",
    flags=re.MULTILINE,
)

HTML_IMAGE_PATTERN = re.compile(
    r"<img[^>]*?>",
    flags=re.IGNORECASE,
)

def clean_markdown(content: str) -> str:
    """
    Clean markdown before chunking.

    Preserve:
        - headings
        - code blocks
        - tables
        - relative links

    Remove:
        - markdown images
        - html images
        - excessive blank lines
    """

    content = IMAGE_PATTERN.sub("", content)

    content = HTML_IMAGE_PATTERN.sub("", content)

    content = re.sub(
        r"\n{3,}",
        "\n\n",
        content,
    )

    return content.strip()

# Split by markdown headers first
HEADERS_TO_SPLIT = [
    ("#", "document"),
    ("##", "section"),
    ("###", "subsection"),
]

header_splitter = MarkdownHeaderTextSplitter(
    headers_to_split_on=HEADERS_TO_SPLIT,
    strip_headers=False,
)

recursive_splitter = RecursiveCharacterTextSplitter(
    chunk_size=MAX_CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
)

def split_markdown(content: str) -> list[Document]:
    """
    First split by markdown headers.

    Then recursively split
    oversized sections.
    """

    header_docs = header_splitter.split_text(content)

    final_docs = []

    for doc in header_docs:

        if len(doc.page_content) <= MAX_CHUNK_SIZE:
            final_docs.append(doc)
            continue

        sub_docs = recursive_splitter.split_documents([doc])

        final_docs.extend(sub_docs)

    return final_docs

def process_markdown_file(
    file_path: Path,
) -> list[Document]:

    content = load_markdown(file_path)

    content = clean_markdown(content)

    docs = split_markdown(content)

    return docs

def enrich_chunk(
    doc: Document,
    source_file: str,
    article_url: str,
) -> str:
    """
    Convert a LangChain Document into a rich chunk.

    This improves retrieval because every chunk
    contains its parent document context.
    """

    lines = []

    document = doc.metadata.get("document", "")
    section = doc.metadata.get("section", "")
    subsection = doc.metadata.get("subsection", "")

    if document:
        lines.append(f"DOCUMENT: {document}")

    if section:
        lines.append(f"SECTION: {section}")

    if subsection:
        lines.append(f"SUBSECTION: {subsection}")

    lines.append(f"SOURCE_FILE: {source_file}")

    if article_url:
        lines.append(f"ARTICLE_URL: {article_url}")

    lines.append("")
    lines.append("CONTENT:")
    lines.append(doc.page_content.strip())

    return "\n".join(lines)

def write_chunk_files():

    output_dir = Path(GENERATED_CHUNKS_DIR)

    if output_dir.exists():
        shutil.rmtree(output_dir)

    output_dir.mkdir(parents=True)

    chunk_count = 0
    article_count = 0

    for md_file in Path(ARTICLES_DIR).glob("*.md"):

        article_count += 1

        docs = process_markdown_file(md_file)

        article_url = ""

        source = md_file.name

        for doc in docs:

            chunk_count += 1

            enriched = enrich_chunk(
                doc=doc,
                source_file=source,
                article_url=article_url,
            )

            chunk_path = output_dir / f"chunk_{chunk_count:06}.md"

            chunk_path.write_text(
                enriched,
                encoding="utf-8",
            )

    return article_count, chunk_count

def create_vector_store():

    vector_store = client.vector_stores.create(
        name=VECTOR_STORE_NAME
    )

    print(f"Vector Store created:")
    print(vector_store.id)

    return vector_store.id

def upload_files(vector_store_id: str):

    file_ids = []

    chunk_dir = Path(GENERATED_CHUNKS_DIR)

    files = sorted(chunk_dir.glob("*.md"))

    print(f"\nUploading {len(files)} chunks...\n")

    for path in files:

        uploaded = client.files.create(
            file=open(path, "rb"),
            purpose="assistants",
        )

        file_ids.append(uploaded.id)

    batch = client.vector_stores.file_batches.create_and_poll(
        vector_store_id=vector_store_id,
        file_ids=file_ids,
    )

    return batch, len(file_ids)

def attach_files(batch):

    print()

    print("Batch Status :", batch.status)

    print("Completed    :", batch.file_counts.completed)

    print("Failed       :", batch.file_counts.failed)

def print_summary(

    article_count,

    chunk_count,

    uploaded_count,

    vector_store_id,

):

    print()

    print("=" * 60)

    print("Embedding Summary")

    print("=" * 60)

    print(f"Articles      : {article_count}")

    print(f"Chunks        : {chunk_count}")

    print(f"Uploaded      : {uploaded_count}")

    print(f"Vector Store  : {vector_store_id}")

    print("=" * 60)

def main():

    print("Preparing chunks...")

    article_count, chunk_count = write_chunk_files()

    print(f"Generated {chunk_count} chunks.")

    vector_store_id = create_vector_store()

    batch, uploaded = upload_files(vector_store_id)

    attach_files(batch)

    print_summary(

        article_count,

        chunk_count,

        uploaded,

        vector_store_id,

    )


if __name__ == "__main__":
    main()