#!/usr/bin/env python3
"""
scripts/ingest.py

One-time ingestion script: reads every question_bank/**/questions.json file,
creates the ExamQuestion collection in Weaviate Cloud with two named vectors
(question_vec + answer_vec via text2vec-openai), and batch-uploads all questions.

Usage:
    python scripts/ingest.py              # ingest (skip if collection already exists)
    python scripts/ingest.py --reset      # delete existing collection then re-ingest
"""

import argparse
import json
import os
import sys
from pathlib import Path

import weaviate
from dotenv import load_dotenv
from weaviate.auth import Auth
from weaviate.classes.config import Configure, DataType, Property, Tokenization

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

COLLECTION_NAME = "ExamQuestion"

SUBJECT_MAP: dict[str, str] = {
    "maths": "Mathematics",
    "biology": "Biology",
    "chemistry": "Chemistry",
    "physics": "Physics",
    "english": "English",
    "history": "History",
    "geography": "Geography",
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).parent.parent


def _subject_from_path(filepath: Path) -> str:
    """Derive a display subject name from the parent folder of questions.json."""
    folder = filepath.parent.name.lower()
    return SUBJECT_MAP.get(folder, folder.capitalize())


def load_all_questions() -> list[dict]:
    """
    Walk question_bank/**/questions.json and return a flat list of normalised
    question dicts ready for upload.
    """
    question_bank = REPO_ROOT / "question_bank"
    if not question_bank.exists():
        sys.exit(f"ERROR: question_bank directory not found at {question_bank}")

    all_questions: list[dict] = []

    for filepath in sorted(question_bank.glob("**/questions.json")):
        subject = _subject_from_path(filepath)
        with open(filepath, encoding="utf-8") as fh:
            raw: list[dict] = json.load(fh)

        for q in raw:
            all_questions.append(
                {
                    "question": q.get("question", "").strip(),
                    "answer": q.get("answer", "").strip(),
                    "subject": subject,
                    "topic": q.get("topic", "General").strip(),
                    "grade": q.get("grade", "").strip(),
                    "institution": q.get("institution", "").strip(),
                    "country": q.get("country", "").strip(),
                }
            )

        print(f"  {len(raw):>4} questions  ←  {filepath.relative_to(REPO_ROOT)}"
              f"  (subject: {subject})")

    return all_questions


# ---------------------------------------------------------------------------
# Weaviate schema
# ---------------------------------------------------------------------------

def create_collection(client: weaviate.WeaviateClient) -> None:
    """
    Create the ExamQuestion collection with:
      - question_vec  named vector  →  embedding of the question text
      - answer_vec    named vector  →  embedding of the answer text  (used for grading)
      - metadata properties keyword-indexed for fast filtering
    """
    client.collections.create(
        name=COLLECTION_NAME,
        vectorizer_config=[
            Configure.NamedVectors.text2vec_openai(
                name="question_vec",
                source_properties=["question"],
                model_name="text-embedding-3-small",
                dimensions=512,
            ),
            Configure.NamedVectors.text2vec_openai(
                name="answer_vec",
                source_properties=["answer"],
                model_name="text-embedding-3-small",
                dimensions=512,
            ),
        ],
        properties=[
            # Vectorised text fields — full-text searchable for BM25 hybrid search
            Property(
                name="question",
                data_type=DataType.TEXT,
                index_filterable=False,
                index_searchable=True,
            ),
            Property(
                name="answer",
                data_type=DataType.TEXT,
                index_filterable=False,
                index_searchable=False,
                skip_vectorization=False,   # vectorised via answer_vec above
            ),
            # Metadata fields — filterable keywords, not vectorised
            Property(
                name="subject",
                data_type=DataType.TEXT,
                tokenization=Tokenization.FIELD,
                index_filterable=True,
                index_searchable=False,
                skip_vectorization=True,
            ),
            Property(
                name="topic",
                data_type=DataType.TEXT,
                tokenization=Tokenization.FIELD,
                index_filterable=True,
                index_searchable=True,      # allows BM25 on topic too
                skip_vectorization=True,
            ),
            Property(
                name="grade",
                data_type=DataType.TEXT,
                tokenization=Tokenization.FIELD,
                index_filterable=True,
                index_searchable=False,
                skip_vectorization=True,
            ),
            Property(
                name="institution",
                data_type=DataType.TEXT,
                tokenization=Tokenization.FIELD,
                index_filterable=True,
                index_searchable=False,
                skip_vectorization=True,
            ),
            Property(
                name="country",
                data_type=DataType.TEXT,
                tokenization=Tokenization.FIELD,
                index_filterable=True,
                index_searchable=False,
                skip_vectorization=True,
            ),
        ],
    )
    print(f"  Collection '{COLLECTION_NAME}' created.\n")


# ---------------------------------------------------------------------------
# Ingestion
# ---------------------------------------------------------------------------

def batch_upload(client: weaviate.WeaviateClient, questions: list[dict]) -> None:
    """Batch-upload all questions; report any failures."""
    collection = client.collections.get(COLLECTION_NAME)

    with collection.batch.dynamic() as batch:
        for q in questions:
            batch.add_object(properties=q)

    failed = batch.failed_objects
    uploaded = len(questions) - len(failed)
    print(f"  Uploaded {uploaded}/{len(questions)} questions successfully.")

    if failed:
        print(f"\n  WARNING: {len(failed)} object(s) failed:")
        for err in failed[:10]:
            print(f"    - {err}")
        if len(failed) > 10:
            print(f"    ... and {len(failed) - 10} more.")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest exam questions into Weaviate Cloud.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete the existing ExamQuestion collection before re-ingesting.",
    )
    args = parser.parse_args()

    # --- Load environment ---
    load_dotenv(REPO_ROOT / ".env")

    weaviate_url = os.getenv("WEAVIATE_URL", "").strip().strip('"')
    weaviate_key = os.getenv("WEAVIATE_API_KEY", "").strip()
    openai_key   = os.getenv("OPENAI_API_KEY", "").strip()

    missing = [k for k, v in {
        "WEAVIATE_URL": weaviate_url,
        "WEAVIATE_API_KEY": weaviate_key,
        "OPENAI_API_KEY": openai_key,
    }.items() if not v]
    if missing:
        sys.exit(f"ERROR: Missing required env vars: {', '.join(missing)}")

    # --- Load questions from disk ---
    print("=" * 55)
    print("Step 1 — Loading questions from question_bank/")
    print("=" * 55)
    questions = load_all_questions()
    print(f"\n  Total: {len(questions)} questions across all subjects.\n")

    # --- Connect to Weaviate ---
    print("=" * 55)
    print("Step 2 — Connecting to Weaviate Cloud")
    print("=" * 55)
    client = weaviate.connect_to_weaviate_cloud(
        cluster_url=weaviate_url,
        auth_credentials=Auth.api_key(weaviate_key),
        headers={"X-OpenAI-Api-Key": openai_key},
    )
    print(f"  Connected. Cluster ready: {client.is_ready()}\n")

    try:
        # --- Handle --reset ---
        if args.reset and client.collections.exists(COLLECTION_NAME):
            client.collections.delete(COLLECTION_NAME)
            print(f"  Deleted existing collection '{COLLECTION_NAME}'.\n")

        # --- Create collection ---
        print("=" * 55)
        print("Step 3 — Creating collection schema")
        print("=" * 55)
        if client.collections.exists(COLLECTION_NAME):
            print(f"  Collection '{COLLECTION_NAME}' already exists — skipping creation.")
            print("  Run with --reset to drop and recreate.\n")
        else:
            create_collection(client)

        # --- Upload ---
        print("=" * 55)
        print("Step 4 — Batch uploading questions")
        print("=" * 55)
        batch_upload(client, questions)

        # --- Final count ---
        collection = client.collections.get(COLLECTION_NAME)
        count = collection.aggregate.over_all(total_count=True).total_count
        print(f"\n  Total objects in Weaviate '{COLLECTION_NAME}': {count}")
        print("\n" + "=" * 55)
        print("Ingestion complete.")
        print("=" * 55)

    finally:
        client.close()


if __name__ == "__main__":
    main()
