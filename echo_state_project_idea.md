# EchoState

**Semantic, event-sourced state for intelligent systems**

EchoState is a Python library that provides durable, inspectable, and semantically searchable state for AI agents and long-running intelligent applications. It combines event sourcing, persistent storage, and vector-based semantic indexing behind a simple, Pythonic interface.

> Think of EchoState as **Git + SQLite + Vector Search — for runtime state**.

---

## 1. Motivation

Modern AI agents and automation systems suffer from a fundamental limitation:

- They lack **long-term memory**
- Their state is **opaque and non-auditable**
- Decisions cannot be **replayed or explained**
- Context handling is **ad hoc and fragile**

Most existing solutions treat “memory” as an afterthought — typically a vector database bolted onto prompts. This leads to noisy retrieval, poor traceability, and brittle systems.

EchoState addresses this by making **state itself** a first-class, persistent, and queryable concept.

---

## 2. Core Idea

EchoState provides a state container that:

- Behaves like a normal Python object (dict / list / model)
- Records all mutations as **append-only events**
- Persists state durably across restarts
- Builds **semantic indexes** over selected parts of state
- Allows retrieval by **meaning, time, and structure**

Vector search is a *derived capability*, not the source of truth.

---

## 3. Design Principles

### 3.1 Event-Sourced by Default
- Every state change is captured as an immutable event
- State can be replayed, inspected, or reconstructed
- Enables auditability and time-travel debugging

### 3.2 Explicit Indexing
- Nothing is indexed unless explicitly configured
- Prevents noise, cost blowups, and irrelevant retrieval
- Indexing policies are declarative and predictable

### 3.3 Local-First and Deterministic
- SQLite as the authoritative store
- Vector index is rebuildable and disposable
- Deterministic state reconstruction

### 3.4 Framework-Agnostic
- No dependency on LangChain, LlamaIndex, etc.
- Designed to sit *below* agent frameworks

---

## 4. Mental Model

EchoState is composed of three layers:

1. **Event Log** – append-only record of state mutations
2. **State Store** – current materialized snapshot
3. **Semantic Index** – vectorized views over selected events

```
Event Log  ──► State Snapshot
     │
     └────► Semantic Index (vector DB)
```

The event log is the single source of truth.

---

## 5. Core Abstractions

### 5.1 EchoState
The primary container, dict-like in usage.

```python
state = EchoState(
    name="agent_state",
    persist="sqlite:///state.db",
    index_keys=["profile", "notes", "decisions"],
)
```

### 5.2 Events
Each mutation generates a structured event:
- timestamp
- operation (set, append, delete, update)
- key / path
- value (normalized)
- metadata (optional)

Events are human-inspectable and replayable.

### 5.3 Indexing Policy
Controls what becomes searchable:
- key-based inclusion
- field annotations (future)
- batching and debouncing

---

## 6. Minimal API (v0.1)

### Write State
```python
state["profile"] = {"user": "Asha", "tier": "Gold"}
state["notes"].append("Asked for refund due to duplicate charge")
```

### Semantic Search
```python
state.search("refund duplicate charge", k=5)
```

### Inspect History
```python
state.history("notes")
```

### Time-Travel Snapshot
```python
state.snapshot(at="2026-01-05T10:30:00Z")
```

---

## 7. Storage Model

### Authoritative Store
- SQLite
- Tables:
  - events
  - state_snapshot
  - metadata

### Semantic Index
- Pluggable vector backend
- Built from normalized event records
- Fully rebuildable from event log

---

## 8. Potential Challenges and Mitigations

This section captures expected engineering challenges and practical mitigation strategies.

### 8.1 State Bloat (Event Log Growth)
**Challenge:** Long-running systems can generate large event logs, leading to slow queries, high storage use, and expensive semantic indexing.

**Mitigations (designed-in):**
- **Retention policies:** TTL by event age, size caps, and per-key retention (planned for v0.2).
- **Compaction:** Periodic creation of **checkpoint snapshots** (materialized state) so replays start from the latest checkpoint rather than from genesis.
- **Selective semantic indexing:** Index only opt-in keys/fields and store embeddings for **derived records**, not raw diffs.
- **Debounce + batch indexing:** Coalesce rapid successive updates (e.g., within 250–1000ms) into a single indexed record.
- **Rebuildable index:** Vector index remains a cache that can be rebuilt from the event log, so it can be truncated independently.

**v0.1 decision:** Provide a simple `max_events` and `index_debounce_ms` option (even if full compaction ships in v0.2).

### 8.2 Concurrency (Toward Multi-Agent)
**Challenge:** Multi-agent or multi-process writes can cause race conditions, inconsistent snapshots, and conflicts in event ordering.

**Mitigations (progressive complexity):**
- **v0.1 scope:** Single-writer (or single-process) recommended; concurrency is explicitly out-of-scope.
- **SQLite locking semantics:** Use transactions for event append + snapshot update. Treat the event append as the primary commit.
- **Optimistic concurrency control (future):** Attach `expected_version` / `etag` to writes.
- **Namespaces:** Partition state by agent/session to reduce contention (v0.5).
- **Conflict resolution (future):** Define merge strategies per key (LWW, CRDT-like for sets/counters, custom resolvers).

**Key principle:** Keep the event log linear per namespace; support parallelism by partitioning rather than attempting a fully global order.

### 8.3 Schema Evolution (Event and State Migrations)
**Challenge:** As an agent’s state model evolves, old events may not replay cleanly into a new structure.

**Mitigations (event-sourcing best practices):**
- **Version every event type:** Include `event_version` and `schema_version`.
- **Upcasters:** Provide a mechanism to transform older event versions into the current representation during replay.
- **Stability via canonical records:** Store normalized event payloads that are intentionally simple (key/path/op/value/metadata).
- **Snapshot migrations:** If snapshots are stored, they must also carry a version and support migration/upcasting.

**v0.1 decision:** Build the event envelope with version fields from day one, even if upcasters ship later.

---

## 9. What EchoState Is *Not*

- Not an agent framework
- Not just a vector DB wrapper
- Not an auto-memory system that indexes everything
- Not tied to any LLM provider

---

## 9. Roadmap

### v0.1 – Core
- Event-sourced state
- Persistence
- Semantic search over selected keys
- History and snapshots

### v0.2 – Memory Hygiene
- Compaction
- Summarization
- TTL / retention policies

### v0.3 – Decision Trace
- Link decisions to state context
- Explainability hooks

### v0.4 – Policies
- Constraints
- Guardrails
- State-level invariants

### v0.5 – Multi-Agent
- Shared state
- Namespaces
- Conflict resolution

---

## 10. Target Use Cases

- AI agents with long-running context
- Customer support automation
- Research assistants and note systems
- Trading / decision automation
- Any system requiring replayable, inspectable state

---

## 11. Positioning

**EchoState is semantic, event-sourced state — not “LLM memory.”**

Memory is a view.
Auditability is the foundation.

---

## 12. Guiding Principle

> *If you cannot explain what the system knew at a given moment, you cannot trust its decisions.*

EchoState is built to make intelligent systems explainable by design.

