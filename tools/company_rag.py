# ============================================================
# COMPANY INTELLIGENCE RAG STORE
#
# Embeds data/jobs/jobs.json (company criteria, CTC tiers,
# interview rounds, common topics) into a local persistent
# ChromaDB collection so students can ask free-form questions
# like "What DSA topics does Amazon ask for 8.5+ CGPA CSE
# graduates?" instead of only browsing exact role/skill matches.
#
# This is intentionally a SEPARATE dataset/index from
# tools/job_search_tool.py's hardcoded self.jobs list, which
# already powers the tested company_agent matching flow.
# Keeping them separate avoids touching working code; consider
# consolidating both onto data/jobs/jobs.json later if you want
# one source of truth.
# ============================================================

import json
import os

import chromadb

JOBS_FILE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "data", "jobs", "jobs.json")
)

CHROMA_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "data", "chroma_store")
)

COLLECTION_NAME = "company_criteria"

_client = None
_collection = None


def _load_jobs() -> list:
    if not os.path.exists(JOBS_FILE):
        return []
    try:
        with open(JOBS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def _job_to_document(job: dict) -> str:
    """Flatten one job record into a natural-language paragraph
    for embedding, so semantic queries match on meaning rather
    than exact field names."""
    skills = ", ".join(job.get("skills", []))
    rounds = "; ".join(job.get("interview_rounds", []))
    topics = "; ".join(job.get("common_topics", []))

    return (
        f"{job.get('company', 'Unknown Company')} hires for {job.get('job_title', job.get('role', ''))} "
        f"({job.get('role', '')}) roles. "
        f"Minimum CGPA requirement: {job.get('min_cgpa', 'Not specified')}. "
        f"Expected skills: {skills or 'Not specified'}. "
        f"Typical CTC range: {job.get('ctc_range', 'Not specified')}. "
        f"Interview process: {rounds or 'Not specified'}. "
        f"Commonly tested topics: {topics or 'Not specified'}. "
        f"Location: {job.get('location', 'Not specified')}. "
        f"Level: {job.get('job_type', 'Not specified')}."
    )


def _job_id(job: dict, index: int) -> str:
    company = str(job.get("company", "unknown")).replace(" ", "_")
    role = str(job.get("role", "role")).replace(" ", "_")
    return f"{company}-{role}-{index}"


def _get_collection():
    """Lazily initialize the persistent Chroma client/collection and
    populate it on first use. Subsequent calls reuse the same
    in-process client so re-embedding only happens once per process."""
    global _client, _collection

    if _collection is not None:
        return _collection

    os.makedirs(CHROMA_DIR, exist_ok=True)
    _client = chromadb.PersistentClient(path=CHROMA_DIR)
    _collection = _client.get_or_create_collection(name=COLLECTION_NAME)

    jobs = _load_jobs()
    if jobs and _collection.count() != len(jobs):
        # Dataset changed size since last index build (or first run) -
        # rebuild cleanly rather than trying to diff records.
        existing_ids = _collection.get()["ids"]
        if existing_ids:
            _collection.delete(ids=existing_ids)

        documents = [_job_to_document(job) for job in jobs]
        ids = [_job_id(job, i) for i, job in enumerate(jobs)]
        metadatas = [
            {
                "company": str(job.get("company", "")),
                "role": str(job.get("role", "")),
                "min_cgpa": float(job.get("min_cgpa", 0) or 0),
                "ctc_range": str(job.get("ctc_range", "")),
                "location": str(job.get("location", "")),
            }
            for job in jobs
        ]
        _collection.add(documents=documents, ids=ids, metadatas=metadatas)

    return _collection


def semantic_search_companies(query: str, n_results: int = 5) -> list:
    """
    Returns up to n_results job records (as dicts with document text +
    metadata) most semantically relevant to the free-form query.
    """
    if not query or not query.strip():
        return []

    collection = _get_collection()
    if collection.count() == 0:
        return []

    result = collection.query(
        query_texts=[query],
        n_results=min(n_results, collection.count()),
    )

    matches = []
    documents = result.get("documents", [[]])[0]
    metadatas = result.get("metadatas", [[]])[0]
    for doc, meta in zip(documents, metadatas):
        matches.append({"document": doc, "metadata": meta})

    return matches
