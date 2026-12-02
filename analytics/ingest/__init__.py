"""Data ingestion: CSV/JSON upload, validation, original-file preservation, quality report."""
from analytics.ingest.pipeline import ingest_files, verify_originals, UserFileProvider, IngestResult, IngestFailed, ENTITY_MODELS

__all__ = ["ingest_files", "verify_originals", "UserFileProvider", "IngestResult", "IngestFailed", "ENTITY_MODELS"]
