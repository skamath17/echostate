# EchoState — User Manual

**Version 0.1 | The complete guide to using EchoState in your applications**

---

## Table of Contents

1. [What is EchoState?](#1-what-is-echostate)
2. [How It Works (Under the Hood)](#2-how-it-works-under-the-hood)
3. [Installation](#3-installation)
4. [Quick Start](#4-quick-start)
5. [Core Concepts](#5-core-concepts)
6. [Full API Reference](#6-full-api-reference)
7. [Use Cases & Examples](#7-use-cases--examples)
8. [Best Practices](#8-best-practices)
9. [Configuration Reference](#9-configuration-reference)
10. [Error Handling](#10-error-handling)
11. [Troubleshooting](#11-troubleshooting)
12. [Limitations (v0.1)](#12-limitations-v01)

---

## 1. What is EchoState?

EchoState is a Python library that gives your application **persistent memory**, **semantic search**, and a **complete audit trail** — with a simple dictionary-like interface.

Think of it as combining three tools into one:

| Tool | What it gives you |
|---|---|
| **SQLite** | Persistent storage that survives restarts |
| **Git** | Full history of every change ever made |
| **Vector Search** | Find data by *meaning*, not just exact keywords |

### Who is it for?

EchoState is designed for:
- **AI agents and chatbots** that need to remember things across sessions
- **Long-running applications** that need durable, inspectable state
- **Audit-sensitive systems** (finance, compliance, healthcare) that must prove what happened and when
- **Any developer** who's tired of losing state on restart or writing custom logging systems

### What does it look like?

```python
from echostate import EchoState

state = EchoState(
    persist="sqlite:///my_app.db",
    index_keys=["notes", "profile"]
)

# Store data
state.set("profile.name", "Alice")
state.set("profile.tier", "Gold")
state.append("notes", "Customer called about overcharge")

# Search by meaning — finds relevant notes even if the words differ
results = state.search("billing complaint", k=5)

# See the full history of what changed
events = state.history("profile")

# Time-travel: what did the state look like last Tuesday?
past = state.snapshot(at="2026-04-07T09:00:00Z")
```

---

## 2. How It Works (Under the Hood)

You don't need to understand this to use EchoState, but it helps explain *why* it behaves the way it does.

```
EchoState
├── SQLite database        — stores events, snapshots, embeddings
├── In-memory dict         — the current state (fast access)
└── Embedding index        — vector search over indexed keys
```

### Every write is an Event

When you call `state.set("profile.tier", "Gold")`, EchoState:
1. Creates an `Event` record `{path: "profile.tier", operation: "set", value: "Gold", timestamp: ...}`
2. Writes the event to SQLite
3. Applies it to the in-memory dict

Both steps happen inside a single database transaction — so they're always in sync, even if your program crashes mid-operation.

### On startup, state is replayed

When you create an `EchoState` instance pointing at an existing database, it:
1. Loads the most recent snapshot (if any)
2. Replays all events after that snapshot

This means your state is always exactly reconstructible from the event log — even if the in-memory dict is discarded.

### Semantic search uses embeddings

When you write to a path listed in `index_keys`, EchoState converts the value to text and runs it through a sentence-transformer model (`all-MiniLM-L6-v2` by default). The resulting vector is stored in SQLite. When you call `search()`, your query is embedded the same way and compared via cosine similarity.

---

## 3. Installation

### From PyPI (recommended)

```bash
pip install echostate
```

### Dev / editable install (if you have the source)

```bash
pip install -e ".[dev]"
```

### Dependencies installed automatically

| Package | Purpose |
|---|---|
| `numpy` | Numeric operations for embedding math |
| `sentence-transformers` | Generates text embeddings for semantic search |

> **Note:** On first use, `sentence-transformers` downloads the default embedding model (~90 MB). This happens once and is cached locally.

---

## 4. Quick Start

Here is a complete working program you can run immediately after installing:

```python
import os
import tempfile
from echostate import EchoState

# Use a temp DB for this demo (use a real path in production)
db_path = os.path.join(tempfile.gettempdir(), "echostate_demo.db")

state = EchoState(
    name="demo",
    persist=f"sqlite:///{db_path}",
    index_keys=["notes"]          # "notes" will be semantically searchable
)

# --- Write data ---
state.set("user.name", "Alice")
state.set("user.tier", "Gold", metadata={"changed_by": "admin"})
state.append("notes", "User requested a refund for duplicate charge")
state.append("notes", "Refund approved and processed")
state.append("notes", "User upgraded their subscription plan")

# --- Read data ---
print(state.get("user.name"))           # Alice
print(state.get("user.tier"))           # Gold
print(state.get("notes"))               # ['User requested...', 'Refund...', 'User upgraded...']

# --- Dictionary-style access (top-level keys only) ---
state["status"] = "active"
print(state["status"])                  # active

# --- Semantic search ---
results = state.search("billing issue", k=3)
for hit in results:
    print(f"[{hit.score:.2f}] {hit.text}")

# --- History ---
for event in state.history("notes"):
    print(f"Event #{event.id}: {event.operation} → {event.value}")

# --- Time-travel snapshot ---
past = state.snapshot(at=1)             # State after the first event
print(past)

state.close()
```

---

## 5. Core Concepts

### 5.1 Paths

EchoState uses **dot-delimited paths** to address data in a nested dictionary:

```python
state.set("a.b.c", 42)
# Creates: {"a": {"b": {"c": 42}}}

state.get("a.b.c")    # → 42
state.get("a.b")      # → {"c": 42}
```

Intermediate dictionaries are created automatically. There is no need to pre-create parent keys.

> **Top-level only for `[]` syntax:** `state["key"]` works for top-level keys. For nested access, always use `state.set("a.b.c", value)` and `state.get("a.b.c")`.

### 5.2 Operations

Every mutation is one of four operations:

| Operation | Method | What it does |
|---|---|---|
| `set` | `state.set(path, value)` | Sets (or overwrites) a value |
| `append` | `state.append(path, item)` | Appends to a list (creates list if needed) |
| `delete` | `state.delete(path)` | Removes a key |
| `update` | (internal) | Alias for `set` in v0.1 |

### 5.3 Event Sourcing

Every mutation is stored as an immutable **Event** in SQLite. Events are never deleted. This gives you:
- Complete history: `state.history()`
- Time travel: `state.snapshot(at=...)`
- Auditability: every change has a timestamp and optional metadata

### 5.4 Semantic Search

EchoState indexes values at paths listed in `index_keys`. Indexing uses `sentence-transformers` to convert text to a vector. Searches compare your query vector to all stored vectors via cosine similarity.

**Key point:** Only paths in `index_keys` are indexed. Everything else is stored but not searchable via `search()`.

```python
state = EchoState(
    index_keys=["notes", "decisions"]   # Only these are semantically searchable
)
```

### 5.5 Metadata

Every write method accepts an optional `metadata` dict. Metadata is arbitrary — store anything useful for later filtering or auditing:

```python
state.set("profile.tier", "Gold", metadata={
    "changed_by": "admin_user",
    "reason": "loyalty upgrade",
    "ticket_id": "TKT-998"
})
```

Metadata flows through to search results and history events.

### 5.6 Snapshots

A snapshot is a point-in-time JSON copy of the full in-memory state, saved to SQLite. On startup, EchoState loads the latest snapshot and only replays events *after* it — making startup fast even with thousands of events.

```python
state.create_snapshot()    # Save a checkpoint now
```

Auto-snapshots can also be configured (see [Configuration Reference](#9-configuration-reference)).

---

## 6. Full API Reference

### `EchoState(...)` — Constructor

```python
state = EchoState(
    name="my_state",
    persist="sqlite:///data.db",
    index_keys=["notes", "profile"],
    embedding_model=None,                     # see below
    auto_load=True,
    lazy_index=False,
    auto_snapshot_every_n_events=None,
    auto_snapshot_every_seconds=None,
)
```

| Parameter | Type | Default | Description |
|---|---|---|---|
| `name` | `str` | `"default"` | Human-readable name for this instance |
| `persist` | `str \| None` | `None` | SQLite URI e.g. `"sqlite:///data.db"`. `None` = in-memory only |
| `index_keys` | `list[str]` | `[]` | Paths to index for semantic search |
| `embedding_model` | `str \| None` | `None` | Sentence-transformer model name. Falls back to `ECHOSTATE_EMBEDDING_MODEL` env var, then `all-MiniLM-L6-v2` |
| `auto_load` | `bool` | `True` | Replay events from DB on init |
| `lazy_index` | `bool` | `False` | Defer embedding generation until `flush_index()` is called |
| `auto_snapshot_every_n_events` | `int \| None` | `None` | Auto-snapshot after every N events |
| `auto_snapshot_every_seconds` | `int \| None` | `None` | Auto-snapshot every N seconds |

---

### `set(path, value, metadata=None)`

Set a value at a dot-delimited path.

```python
state.set("user.name", "Alice")
state.set("config.debug", True)
state.set("scores", [10, 20, 30])
state.set("user.profile.tier", "Gold", metadata={"reason": "upgrade"})
```

- Creates intermediate dicts automatically
- Value must be JSON-serializable (str, int, float, bool, list, dict, None)
- Overwrites any existing value at the path

---

### `get(path, default=None)`

Get a value at a dot-delimited path.

```python
name = state.get("user.name")                  # "Alice"
tier = state.get("user.tier", "Bronze")        # "Bronze" if not set
profile = state.get("user.profile")            # Returns the full sub-dict
```

- Returns `default` (default: `None`) if path does not exist
- Does not raise an error for missing paths

---

### `append(path, item, metadata=None)`

Append an item to a list at the given path. Creates the list if it doesn't exist yet.

```python
state.append("notes", "First note")
state.append("notes", "Second note")
state.get("notes")    # ["First note", "Second note"]

state.append("events", {"type": "login", "user": "alice"}, metadata={"ip": "1.2.3.4"})
```

- Raises `EchoStatePathError` if the path exists but is not a list

---

### `delete(path, metadata=None)`

Delete the value at a path.

```python
state.delete("user.old_field")
state.delete("temp_data", metadata={"reason": "cleanup"})
```

- Deleted events are still in the event log (deletion is also an event)
- Delete events are not indexed for semantic search

---

### `search(query, k=5, filters=None)`

Semantically search over indexed data.

```python
results = state.search("billing complaint", k=5)
results = state.search("customer upgrade", k=10, filters={"priority": "high"})

for hit in results:
    print(hit.score)       # float: cosine similarity (0.0–1.0, higher = more similar)
    print(hit.path)        # str: the path where it was stored, e.g. "notes"
    print(hit.text)        # str: the indexed text value
    print(hit.event_id)    # int: the original event ID
    print(hit.metadata)    # dict | None: metadata from the original write
```

**Score interpretation:**

| Score | Meaning |
|---|---|
| 0.9 – 1.0 | Near-identical meaning |
| 0.75 – 0.9 | Very similar |
| 0.6 – 0.75 | Somewhat related |
| < 0.6 | Weakly related |

- Only paths in `index_keys` appear in results
- `filters` are applied post-search (metadata must contain matching key-value pairs)
- Returns results sorted by similarity, highest first

---

### `history(path=None, filters=None, limit=None)`

Retrieve events from the event log.

```python
# All events, most recent first
all_events = state.history()

# Events for one path only
notes_events = state.history("notes")

# With metadata filter and cap
recent = state.history("notes", filters={"user_id": "u-42"}, limit=20)

for event in notes_events:
    print(event.id)           # int: auto-incrementing event ID
    print(event.timestamp)    # int: epoch milliseconds
    print(event.path)         # str: dot-delimited path
    print(event.operation)    # str: "set" | "append" | "delete" | "update"
    print(event.value)        # Any: the stored value
    print(event.metadata)     # dict | None
```

- Returns events ordered by event ID, **descending** (most recent first)
- `path` is an exact match filter (not prefix)
- `filters` match against event metadata (Python-side filtering in v0.1)

---

### `snapshot(at=None)`

Reconstruct the full state at a point in time.

```python
# Current state
current = state.snapshot()

# At a specific event ID (integer)
at_event_5 = state.snapshot(at=5)

# At an ISO 8601 timestamp
on_monday = state.snapshot(at="2026-04-07T09:00:00Z")

# At epoch milliseconds
at_ms = state.snapshot(at=1744000000000)
```

Returns a plain `dict` — a copy of the full state at that point. Does not modify the live state.

---

### `create_snapshot()`

Manually create a snapshot checkpoint.

```python
state.create_snapshot()
```

Snapshots speed up future `load()` calls by avoiding full event replay. Recommended after bulk writes.

---

### `rebuild_index()`

Re-generate all embeddings from scratch.

```python
state.rebuild_index()
```

Useful when:
- You change `embedding_model`
- The embeddings table gets corrupted
- You change `index_keys` and want to re-index old data

---

### `flush_index()`

Trigger embedding generation for any pending events (only relevant when `lazy_index=True`).

```python
state = EchoState(persist="db.db", index_keys=["notes"], lazy_index=True)
state.append("notes", "Note 1")
state.append("notes", "Note 2")
# Search won't find anything yet...
state.flush_index()
# Now search works
```

---

### `close()`

Close the database connection and free resources.

```python
state.close()
```

Always call `close()` when done, or use a context manager:

```python
with EchoState(persist="sqlite:///data.db") as state:
    state.set("x", 1)
# Automatically closed
```

---

### Dictionary interface

`EchoState` implements Python's `MutableMapping`, so standard dict operations work for **top-level keys**:

```python
state["status"] = "active"       # same as state.set("status", "active")
val = state["status"]            # same as state.get("status")
del state["status"]              # same as state.delete("status")

"status" in state                # True/False
len(state)                       # number of top-level keys
list(state.keys())               # top-level keys
```

> For nested paths (`"a.b.c"`), always use `set()` / `get()` — bracket syntax only works at the top level.

---

## 7. Use Cases & Examples

### 7.1 AI Chatbot with Memory

Give your chatbot long-term memory that survives restarts, with the ability to find relevant past conversations:

```python
from echostate import EchoState

memory = EchoState(
    name="chatbot_memory",
    persist="sqlite:///chatbot.db",
    index_keys=["conversations"],
    auto_snapshot_every_n_events=500
)

def on_user_message(user_id: str, message: str, bot_reply: str):
    memory.append("conversations", f"User: {message} | Bot: {bot_reply}", metadata={
        "user_id": user_id,
        "session": "sess_001"
    })

def find_similar_conversations(topic: str, k=5):
    return memory.search(topic, k=k)

# On restart — state is automatically reloaded
```

### 7.2 Customer Support System

Track customer interactions and audit every state change:

```python
from echostate import EchoState

crm = EchoState(
    persist="sqlite:///crm.db",
    index_keys=["interactions", "notes"]
)

# Log an interaction
crm.append("interactions", "Customer reported billing error on invoice #4421", metadata={
    "customer_id": "cust_789",
    "agent": "agent_jane",
    "ticket": "TKT-1023"
})

# Update customer status
crm.set("customers.cust_789.status", "escalated", metadata={
    "reason": "unresolved billing issue",
    "agent": "agent_jane"
})

# Find similar past issues
results = crm.search("billing error invoice", k=10)

# Full agent audit trail
history = crm.history("interactions", filters={"agent": "agent_jane"})
```

### 7.3 ML Experiment Tracker

Track runs, hyperparameters, metrics and notes — and search by idea:

```python
from echostate import EchoState

tracker = EchoState(
    persist="sqlite:///experiments.db",
    index_keys=["run_notes", "hypotheses"]
)

run_id = "run_042"
tracker.set(f"runs.{run_id}.config", {"lr": 0.001, "epochs": 50, "batch_size": 32})
tracker.set(f"runs.{run_id}.metrics", {"accuracy": 0.94, "loss": 0.18})
tracker.append("run_notes", f"Run {run_id}: Used dropout 0.3 to reduce overfitting", metadata={"run_id": run_id})

# Find runs where dropout was discussed
results = tracker.search("regularization overfitting", k=5)
```

### 7.4 Audit Log for a Financial App

Record every state change with full traceability:

```python
from echostate import EchoState

ledger = EchoState(
    persist="sqlite:///ledger.db",
    index_keys=["transactions"]
)

ledger.set("accounts.acc_001.balance", 10000.00, metadata={
    "action": "deposit",
    "reference": "DEP-001",
    "authorized_by": "system"
})

ledger.append("transactions", "Deposit of $10,000 from external wire transfer", metadata={
    "amount": 10000.00,
    "account": "acc_001",
    "reference": "DEP-001"
})

# Prove the balance at end of day on a specific date
eod_state = ledger.snapshot(at="2026-04-07T23:59:59Z")
print(eod_state["accounts"]["acc_001"]["balance"])
```

### 7.5 Personal Knowledge Base / Note-Taking

Store notes and find them later by idea, not just exact words:

```python
from echostate import EchoState

kb = EchoState(
    persist="sqlite:///notes.db",
    index_keys=["notes"]
)

kb.append("notes", "The flywheel effect describes how small consistent efforts compound over time")
kb.append("notes", "James Clear argues habits are built through cue-routine-reward loops")
kb.append("notes", "Deep work requires eliminating distraction for cognitively demanding tasks")

# Natural language search — no exact keywords needed
results = kb.search("how to build good habits", k=3)
for hit in results:
    print(f"[{hit.score:.2f}] {hit.text}")
```

### 7.6 Background Job State

Track long-running job progress with recovery on failure:

```python
from echostate import EchoState

jobs = EchoState(
    persist="sqlite:///jobs.db",
    index_keys=["job_logs"],
    auto_snapshot_every_n_events=100
)

def process_batch(job_id: str, batch_num: int):
    jobs.set(f"jobs.{job_id}.status", "running", metadata={"batch": batch_num})
    jobs.set(f"jobs.{job_id}.last_batch", batch_num)
    jobs.append("job_logs", f"Processed batch {batch_num} of job {job_id}")

def resume_job(job_id: str):
    last_batch = jobs.get(f"jobs.{job_id}.last_batch", default=0)
    print(f"Resuming from batch {last_batch}")
    return last_batch
```

---

## 8. Best Practices

### Be selective with `index_keys`

Indexing every path is wasteful and slows searches. Index only paths whose *values* are text you'd want to search:

```python
# Good
index_keys=["notes", "decisions", "observations"]

# Avoid
index_keys=["user.id", "config.debug", "raw_bytes"]
```

### Use metadata to tag events

Metadata lets you filter history and search results. Tag writes with user IDs, session IDs, source systems, or anything relevant:

```python
state.append("notes", "...", metadata={
    "user_id": "u-99",
    "session_id": "sess-42",
    "source": "web_ui"
})
```

### Use consistent path structures

Pick a naming convention and stick to it:

```python
# Good: predictable and queryable
state.set("users.u001.profile.tier", "Gold")
state.set("users.u002.profile.tier", "Silver")

# Hard to work with
state.set("alice_tier", "Gold")
state.set("bob_profile", {"tier": "Silver"})
```

### Create snapshots during bulk writes

If you write thousands of events at once, create a snapshot at the end so future startups don't replay the whole log:

```python
for item in large_dataset:
    state.append("records", item)
state.create_snapshot()
```

### Always close the connection

Use `state.close()` or a context manager to avoid file locks:

```python
with EchoState(persist="sqlite:///data.db", index_keys=["notes"]) as state:
    state.append("notes", "hello")
```

### Use `lazy_index` for bulk imports

If loading a lot of historical data, defer indexing until the end:

```python
state = EchoState(persist="db.db", index_keys=["notes"], lazy_index=True)
for note in thousands_of_notes:
    state.append("notes", note)
state.flush_index()    # Index all at once
```

---

## 9. Configuration Reference

### Environment Variable

| Variable | Default | Description |
|---|---|---|
| `ECHOSTATE_EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Override the default embedding model |

```bash
export ECHOSTATE_EMBEDDING_MODEL="sentence-transformers/paraphrase-MiniLM-L3-v2"
```

### Using a Different Embedding Model

```python
state = EchoState(
    persist="db.db",
    index_keys=["notes"],
    embedding_model="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)
```

Common options (from `sentence-transformers`):

| Model | Speed | Accuracy | Notes |
|---|---|---|---|
| `all-MiniLM-L6-v2` | Fast | Good | Default. Best balance |
| `all-mpnet-base-v2` | Slower | Better | If accuracy matters more |
| `paraphrase-multilingual-MiniLM-L12-v2` | Medium | Good | Supports 50+ languages |

> After changing the model, call `state.rebuild_index()` to re-generate all embeddings with the new model.

### Auto-Snapshot Configuration

```python
state = EchoState(
    persist="db.db",
    auto_snapshot_every_n_events=1000,    # Snapshot every 1000 events
    auto_snapshot_every_seconds=3600,     # OR every hour (whichever comes first)
)
```

---

## 10. Error Handling

```python
from echostate import EchoState, EchoStatePathError, EchoStateSerializationError

state = EchoState(persist="sqlite:///data.db", index_keys=["notes"])

# EchoStatePathError — path conflict (e.g. appending to a non-list)
try:
    state.set("x", "hello")
    state.append("x", "world")      # x is a string, not a list
except EchoStatePathError as e:
    print(f"Path error: {e}")

# EchoStateSerializationError — value cannot be stored as JSON
try:
    state.set("func", lambda x: x)  # Functions are not JSON-serializable
except EchoStateSerializationError as e:
    print(f"Serialization error: {e}")

state.close()
```

**Storable types:** `str`, `int`, `float`, `bool`, `None`, `list`, `dict` (and nested combinations).

**Not storable:** functions, class instances, file handles, numpy arrays (convert to list first), datetime objects (convert to ISO string first).

---

## 11. Troubleshooting

### Search returns no results

1. Check the path is in `index_keys`:
   ```python
   print(state.index_keys)    # Should contain your path
   ```
2. Check events actually exist:
   ```python
   print(len(state.history("notes")))    # Should be > 0
   ```
3. If you used `lazy_index=True`, flush it:
   ```python
   state.flush_index()
   ```
4. Rebuild the index:
   ```python
   state.rebuild_index()
   ```

### State not persisting across restarts

Make sure `persist` is set to a real file path:
```python
# Wrong — in-memory only
state = EchoState()

# Correct
state = EchoState(persist="sqlite:///my_data.db")
```

### "Database is locked" error

EchoState v0.1 does not support concurrent multi-process access to the same SQLite file. Use a single process, or use separate database files per process.

### Slow first search

The embedding model loads on first use. This takes a few seconds. Subsequent calls are fast because the model stays in memory.

### Storing non-JSON types

Convert before storing:
```python
import numpy as np
from datetime import datetime

# numpy array → list
state.set("embedding", my_array.tolist())

# datetime → ISO string
state.set("created_at", datetime.utcnow().isoformat())
```

### High memory use with large indexes

The v0.1 search is brute-force (all embeddings loaded into memory for comparison). If you have tens of thousands of indexed events, memory use will grow. Mitigation:
- Be selective with `index_keys`
- Use `k` conservatively

---

## 12. Limitations (v0.1)

EchoState v0.1 is a solid foundation, but it's worth knowing what's not there yet:

| Limitation | Notes |
|---|---|
| **Single-process only** | SQLite is not safe for concurrent writes from multiple processes |
| **Brute-force search** | No ANN index; all embeddings loaded for each query. Scales to thousands, not millions |
| **Metadata filtering is Python-side** | `history(filters=...)` and `search(filters=...)` filter in Python after DB fetch — not via SQL |
| **No encryption** | The SQLite file stores values as plain JSON |
| **No TTL / expiry** | Events and embeddings are kept forever |

---

## Summary

EchoState in three lines:

```python
state = EchoState(persist="sqlite:///app.db", index_keys=["notes"])
state.append("notes", "anything you want to remember", metadata={"who": "alice"})
results = state.search("things alice mentioned", k=5)
```

That's persistent memory + semantic search + full audit log, in one library.

---

*EchoState v0.1 — MIT License*
