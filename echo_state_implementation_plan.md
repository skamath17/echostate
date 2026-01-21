# EchoState v0.1 – Implementation Plan (Revised)

This document incorporates review feedback to ensure EchoState v0.1 is **correct-by-construction**, minimizes rework, and reinforces the core mental model:

> **Event log is authoritative. Indexes are disposable.**

---

## 1. Scope and Non‑Goals (v0.1)

### In Scope
- Single-process, single-writer usage
- Local-first persistence using SQLite
- Event-sourced state with deterministic replay
- Semantic search over explicitly indexed keys
- Manual index rebuild

### Explicitly Out of Scope
- Multi-agent concurrency
- Distributed writes
- Automatic compaction or summarization
- Permissions or access control
- Tight integration with agent frameworks

---

## 2. Core Data Model

### 2.1 Event Envelope
Every state mutation is recorded as an immutable event.

**Fields:**
- `id` (INTEGER PRIMARY KEY AUTOINCREMENT)
- `timestamp` (INTEGER, epoch ms)
- `path` (TEXT) — dot-delimited state path
- `operation` (TEXT) — set | append | delete | update
- `value` (TEXT, JSON-serialized)
- `event_version` (INTEGER, default = 1)
- `metadata` (TEXT, JSON, optional)

**Design notes:**
- `event_version` refers to the schema of the event envelope.
- Event log is append-only.

#### Metadata usage (recommended, v0.1)
`metadata` is optional and intended for traceability and filtering.

Common fields:
- `trace_id` — link events to a request/agent step
- `session_id` — group events by session/episode
- `user_id` — multi-user applications
- `agent_id` — multi-agent systems (even if single-writer in v0.1)
- `tags` — list of lightweight labels

Example:
```python
state.set(
    "profile.tier",
    "Gold",
    metadata={"trace_id": "t-123", "session_id": "s-9", "user_id": "u-42"}
)
```

---

### 2.2 State Snapshot
Snapshots are materialized checkpoints used to accelerate replay.

**Table: `snapshots`**
- `id` (INTEGER PRIMARY KEY AUTOINCREMENT)
- `last_event_id` (INTEGER NOT NULL)
- `snapshot` (TEXT, JSON-serialized state)
- `timestamp` (INTEGER)

**Notes:**
- Multiple snapshots are allowed.
- Replay starts from the latest snapshot ≤ target time.

---

## 3. Initialization and Loading

EchoState should behave predictably on startup and when pointed at an existing database.

### 3.1 New vs Existing Database
- If the database/tables do not exist, EchoState initializes them.
- If the database exists, EchoState loads state from it.

### 3.2 Auto-load behavior (v0.1 default)
- **Default:** auto-load on initialization.
  - Load latest snapshot.
  - Replay remaining events.
  - Materialize in-memory state.

This means:
```python
state = EchoState(persist="sqlite:///state.db", index_keys=[...])
# state is ready immediately
```

### 3.3 Optional explicit load
Provide `auto_load=False` for advanced cases:
- `state.load()` performs the snapshot+replay sequence.

Rationale: some users may want to control startup cost in very large logs.

---

## 4. SQLite Schema (Authoritative Store)

### Tables
- `events`
- `snapshots`
- `metadata`

### Required Indexes
```sql
CREATE INDEX idx_events_timestamp ON events(timestamp);
CREATE INDEX idx_events_path ON events(path);
```

---

## 5. State Mutation APIs

EchoState provides explicit, path-based APIs for state mutations. These are the **primary and reliable mechanism** in v0.1.

### 5.1 Path-Based Operations

#### `state.set(path, value, metadata=None)`
Sets a value at the given dot-delimited path.

**Parameters:**
- `path` (str) — dot-delimited path (e.g., `"a.b.c"`)
- `value` — any JSON-serializable value
- `metadata` (dict, optional) — event metadata

**Behavior:**
- Intermediate dicts are created automatically if missing
- If an intermediate path exists but is **not a dict**, raises `EchoStatePathError`
- Generates a `set` event and appends to the event log
- Updates in-memory state atomically with event append

**Example:**
```python
state.set("profile.tier", "Gold", metadata={"user_id": "u-42"})
# Creates {"profile": {"tier": "Gold"}} if missing
```

#### `state.get(path, default=None)`
Retrieves the value at the given path.

**Parameters:**
- `path` (str) — dot-delimited path
- `default` — value to return if path doesn't exist

**Returns:** The value at the path, or `default` if not found.

**Example:**
```python
tier = state.get("profile.tier", "Bronze")
```

#### `state.append(path, item, metadata=None)`
Appends an item to a list at the given path.

**Parameters:**
- `path` (str) — path to a list value
- `item` — value to append (must be JSON-serializable)
- `metadata` (dict, optional) — event metadata

**Behavior:**
- If the path doesn't exist, creates a new list `[item]`
- If the path exists but is **not a list**, raises `EchoStatePathError`
- Generates an `append` event and appends to the event log
- Updates in-memory state atomically

**Example:**
```python
state.append("notes", "Customer requested refund", metadata={"trace_id": "t-123"})
```

#### `state.delete(path, metadata=None)`
Deletes a value at the given path.

**Parameters:**
- `path` (str) — path to delete
- `metadata` (dict, optional) — event metadata

**Behavior:**
- If the path doesn't exist, raises `KeyError` (or `EchoStatePathError`)
- Generates a `delete` event and appends to the event log
- Updates in-memory state atomically

**Example:**
```python
state.delete("profile.tier")
```

### 5.2 Dictionary-Style Access

For convenience, EchoState supports dictionary-style access for **top-level keys only**.

**Supported operations:**
- `state[key] = value` — equivalent to `state.set(key, value)`
- `del state[key]` — equivalent to `state.delete(key)`
- `state[key]` — equivalent to `state.get(key)` (raises `KeyError` if missing)

**Limitations (v0.1):**
- Nested dictionary access like `state["a"]["b"]["c"] = value` is **not supported**
- Use `state.set("a.b.c", value)` for nested paths

**Example:**
```python
state["profile"] = {"user": "Asha", "tier": "Gold"}
tier = state["profile"]["tier"]  # Works, but not tracked as mutation
state.set("profile.tier", "Platinum")  # Preferred for nested updates
```

### 5.3 Error Handling

EchoState follows a **fail-fast** philosophy for state mutations.

**Error conditions:**
- **Type conflicts:** Setting a child path where parent is not a dict → `EchoStatePathError`
- **Append to non-list:** Appending to a path that exists but is not a list → `EchoStatePathError`
- **Serialization failures:** Non-JSON-serializable values → `EchoStateSerializationError`
- **Database locked:** SQLite locked by another process → `EchoStateLockedError`

**Design principle:**
- Errors that compromise correctness **raise immediately**
- No silent type coercion or implicit conversions
- Event log integrity is preserved even if indexing fails

### 5.4 Atomicity

All state mutations are atomic:
- Event append and state update occur in a **single SQLite transaction**
- Event append is the primary commit point
- If event append succeeds, state update is guaranteed
- If event append fails, no state change occurs

---

## 6. Replay, History, and Snapshots

### 6.1 Replay Algorithm
1. Load the latest snapshot (if any)
2. Load events with `id > last_event_id`
3. Apply events sequentially to in-memory state

### 6.2 Snapshot Creation Strategy (v0.1)
Snapshots are checkpoints to accelerate replay. They are **not** created on every write.

**Manual snapshots (primary, v0.1):**
- `state.create_snapshot()`
  - Materializes the current state and records `last_event_id`
  - Stored as a JSON snapshot in SQLite

**Optional auto-snapshot (simple policy, v0.1):**
- `auto_snapshot_every_n_events` (default: disabled)
- `auto_snapshot_every_seconds` (default: disabled)

If enabled, EchoState will create a snapshot when either threshold is exceeded since the last snapshot.

**Defaults (recommended):**
- Manual only by default to keep performance predictable

### 6.3 History APIs

#### `state.history(path=None, filters=None, limit=None)`

Returns an ordered list of events from the event log.

Parameters:
- `path` — optional dot-delimited path to filter events (exact match)
- `filters` — optional dict of metadata fields to match (e.g., `{ "user_id": "u-42" }`)
- `limit` — optional maximum number of events to return (most recent first)

Behavior:
- Events are ordered by descending timestamp / event_id.
- If `limit` is not provided, all matching events are returned.
- Metadata filtering is best-effort in v0.1 (may be applied post-query in Python).

Example:
```python
state.history("notes", filters={"session_id": "s-9"}, limit=100)
```

---

## 7. Semantic Indexing

### 7.1 Search API and Return Format (v0.1)

To ensure API consistency, `state.search()` returns **search results, not raw values**.

```python
results = state.search("refund duplicate charge", k=5)
```

Each result is a lightweight record with:
- `event_id`
- `path`
- `text` (derived record that was embedded)
- `score` (similarity score)
- `metadata` (event metadata)
- `timestamp`

**Design rationale:**
- Returning events preserves auditability and context.
- Users can always reconstruct values via `state.snapshot(at=event_id)` if needed.

> Future extension: helper methods like `search_values()` or `search_latest_values()` may be added, but v0.1 keeps semantics explicit.

---

### 7.2 Embedding Model (v0.1)

EchoState stores `model_id` alongside embeddings to support rebuilds and future model upgrades.

#### Default model
- **Default:** `sentence-transformers/all-MiniLM-L6-v2`
- **Default `model_id`:** `st:all-MiniLM-L6-v2`

> The exact string is recorded as `model_id` in the embeddings table so the index can be audited and rebuilt consistently.

#### Configuration mechanism (simple, v0.1)
Users can configure embeddings via constructor arguments:

```python
state = EchoState(
    name="agent_state",
    persist="sqlite:///state.db",
    index_keys=["notes", "profile"],
    embedding_model="sentence-transformers/all-MiniLM-L6-v2",
)
```

Optional environment override (useful for deployments):
- `ECHOSTATE_EMBEDDING_MODEL`

Resolution order:
1) explicit constructor arg
2) `ECHOSTATE_EMBEDDING_MODEL`
3) default model

#### When embeddings are computed
- **Synchronous by default (v0.1):** embedding is computed during the same call that appends the event **after** the event is committed.
- Rationale: keeps behavior predictable and avoids hidden background workers.

Optional `lazy_index=True` (v0.1):
- If enabled, events are written immediately and embedding is deferred.
- Deferred items are indexed when:
  - `state.rebuild_index()` is called, or
  - `state.flush_index()` is called (simple explicit trigger).

#### Changing models
- If `embedding_model` changes, users should call:
  - `state.rebuild_index()`

This truncates the existing embeddings and re-embeds all eligible derived records with the new model, updating `model_id` accordingly.

---

### 7.3 Index Storage

**Default (v0.1): SQLite-based embeddings**

**Table: `embeddings`**
- `id` (INTEGER PRIMARY KEY AUTOINCREMENT)
- `event_id` (INTEGER)
- `path` (TEXT)
- `text` (TEXT)
- `embedding` (BLOB)
- `model_id` (TEXT)
- `metadata` (TEXT)

Similarity search is implemented in Python (NumPy cosine distance).

> The vector index is fully rebuildable from the event log and is never authoritative.

---

### 7.4 Index Operations

### Derived Record Semantics (v0.1)
For each indexed event, EchoState creates a **derived record** — a normalized text representation suitable for embedding and semantic retrieval. Derived records are deterministic and replayable.

Indexing rules by operation:
- **set operation**: The value is converted to text.
  - Strings are indexed as-is
  - Dicts/lists are serialized to compact JSON
  - Primitives use `str(value)`
- **append operation**: Only the **appended item** is indexed (not the full list), with lightweight path context.
- **delete operation**: Not indexed (deletions do not produce searchable semantic content).
- **update operation**: The updated value is indexed using the same rules as `set`.

These rules keep embeddings granular, reduce noise, and preserve the principle that the vector index is a derived, disposable view.

---

#### `state.search(query, k=5, filters=None)` (return format, v0.1)

`search()` returns a list of **SearchHit** objects ordered by descending similarity.

Each hit includes:
- `event_id`
- `score`
- `path`
- `operation`
- `text`
- `metadata`
- optional `value` (best-effort)

#### `state.rebuild_index()`
- Truncates embedding table
- Replays events
- Regenerates embeddings

#### Optional `state.flush_index()` (if `lazy_index=True`)
- Indexes any pending derived records

---

## 8. Schema Evolution Strategy (Early Foundations)

- Every event carries `event_version`
- Replay pipeline supports **upcasters** (identity in v0.1)
- Snapshots also carry implicit schema version

> Event normalization is kept intentionally simple to reduce future migration cost.

---

## 9. Concurrency Model (v0.1 Constraint)

- Single writer assumed
- Writes must be serialized
- SQLite locking relied upon for safety

Future versions will add:
- optimistic concurrency
- namespaces
- merge strategies

---

## 10. Development Order (Recommended)

1. Event model + SQLite append logic
2. Snapshot creation and replay correctness
3. State mutation APIs
4. History and snapshot APIs
5. Semantic indexing (SQLite + NumPy)
6. `rebuild_index()`
7. Documentation + examples

---

## 11. Acceptance Criteria (v0.1)

- State survives process restart
- Full replay yields identical state
- History is inspectable and ordered
- Semantic search returns relevant past facts
- Index can be deleted and rebuilt without data loss

---

## 12. Guiding Principle

> *If the vector index disappears, EchoState must still function correctly.*

This principle governs all v0.1 design decisions.

---

## 13. Error Handling (v0.1)

EchoState raises clear, explicit exceptions for common failure modes.

### Error classes
- `EchoStateLockedError` — SQLite database is locked by another process
- `EchoStateSerializationError` — value cannot be JSON-serialized
- `EchoStatePathError` — invalid path operation (e.g., setting a child under a non-dict)
- `EchoStateEmbeddingError` — embedding generation fails (only for synchronous indexing)

### Error handling philosophy
- Errors that compromise correctness **raise immediately**.
- Non-critical failures (e.g., embedding failures when `lazy_index=True`) are **logged as warnings** and do not block state persistence.
- Event log integrity is always preserved, even if indexing fails.

