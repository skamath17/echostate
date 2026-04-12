# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run all tests
pytest

# Run a single test file
pytest tests/test_basic.py

# Run a single test
pytest tests/test_basic.py::TestClassName::test_method_name

# Format code
black echostate/

# Lint
ruff check echostate/
```

Line length is 100 characters (`black` and `ruff` are both configured to this in `pyproject.toml`).

## Architecture

EchoState is a Python library providing event-sourced, semantically searchable state for AI agents. It is structured as a thin coordinating layer over three subsystems:

```
EchoState (state.py)
├── Database (database.py)      — SQLite persistence (events, snapshots, embeddings)
├── EmbeddingIndex (embeddings.py) — sentence-transformers vector search
└── path_utils.py               — dot-path operations on nested dicts
```

### Core data flow

Every mutation (`set`, `append`, `delete`) writes an `Event` to SQLite before applying it to the in-memory `_state` dict. Both happen inside a single `db.transaction()` so they're atomic. On startup, `load()` replays events from the last snapshot forward to reconstruct `_state`.

### Event model

`Event` (event.py) has: `id`, `timestamp` (epoch ms), `path` (dot-delimited), `operation` (`set|append|delete|update`), `value` (any JSON-serializable), `event_version`, `metadata` (arbitrary dict). Values are stored as JSON blobs in SQLite.

### Semantic search

`index_keys` selects which paths are indexed. On each indexed write, `EmbeddingIndex.create_derived_record()` converts the event value to text, then `sentence-transformers` generates a float32 embedding stored as raw bytes in the `embeddings` table. Search is brute-force cosine similarity (no ANN index in v0.1). The embedding model defaults to `all-MiniLM-L6-v2` but can be overridden via `ECHOSTATE_EMBEDDING_MODEL` env var or constructor arg.

### Snapshots

Snapshots serialize `_state` to JSON in the `snapshots` table alongside `last_event_id`. On load, the latest snapshot is used as a base, then only subsequent events are replayed. `snapshot(at=...)` supports time-travel by finding the nearest snapshot and replaying forward to the target timestamp or event ID.

### SQLite schema

Four tables: `events`, `snapshots`, `metadata`, `embeddings`. Path and timestamp columns are indexed. Metadata filtering (`history(filters={...})`) is done in Python (not SQL) in v0.1.

### `EchoState` as `MutableMapping`

`EchoState` implements `MutableMapping`, so `state["key"]` / `state["key"] = val` work, but these only operate on **top-level keys**. The full path API (`state.set("a.b.c", val)`) is needed for nested access.
