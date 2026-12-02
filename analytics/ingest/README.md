# Ingestion
`ingest_files(paths, store_dir)` takes CSV/JSON files named by entity (`matches.csv`, `drafts.json`, ...; see `ENTITY_MODELS`).
CSV lists use `|` (roles, tags, objectives). Originals are copied byte-for-byte (sha256-prefixed, read-only) before any
validation, even for invalid files; `verify_originals` re-hashes them. Bad rows are rejected and reported with file#row,
never repaired; blanks stay None. Output: dataset of accepted rows plus quality report (file-level, row-level, cross-reference).
Uploaded rows labelled synthetic are flagged. Fixtures in `data/demo/bad_fixtures` are SYNTHETIC and deliberately broken.
