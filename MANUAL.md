# EchoState Manual

**A Beginner-Friendly Guide to Semantic, Event-Sourced State**

---

## Table of Contents

1. [What is EchoState?](#what-is-echostate)
2. [Why Do You Need EchoState?](#why-do-you-need-echostate)
3. [Core Concepts](#core-concepts)
4. [Getting Started](#getting-started)
5. [Common Use Cases](#common-use-cases)
6. [API Reference](#api-reference)
7. [Best Practices](#best-practices)
8. [Troubleshooting](#troubleshooting)

---

## What is EchoState?

EchoState is a Python library that gives your applications **memory** and **auditability**. Think of it as a smart notebook for your code that:

- **Remembers everything** - Every change you make is saved permanently
- **Understands meaning** - You can search by what things mean, not just exact words
- **Shows history** - See exactly what happened and when
- **Survives restarts** - Your data persists even if your program crashes

### Real-World Analogy

Imagine you're building a customer service chatbot. Without EchoState:
- ❌ The bot forgets previous conversations when it restarts
- ❌ You can't search for "refund requests" - you'd need exact keywords
- ❌ You can't see what the bot knew when it made a decision
- ❌ If something goes wrong, you have no way to debug what happened

With EchoState:
- ✅ The bot remembers all past conversations
- ✅ You can search "refund requests" and find relevant conversations
- ✅ You can see exactly what information the bot had at any moment
- ✅ You can replay events to understand what went wrong

---

## Why Do You Need EchoState?

### The Problem with Regular Variables

In normal Python code, you might do this:

```python
# Regular Python dictionary
customer_data = {
    "name": "Alice",
    "tier": "Gold",
    "notes": []
}

customer_data["notes"].append("Requested refund")
customer_data["tier"] = "Platinum"
```

**Problems:**
1. **Lost on restart** - If your program stops, all data is gone
2. **No history** - You can't see when "tier" changed or why
3. **No search** - Can't find "refund" conversations easily
4. **No audit trail** - Can't prove what happened when

### How EchoState Solves This

```python
from echostate import EchoState

# EchoState dictionary - persists everything
state = EchoState(
    persist="sqlite:///customer_data.db",
    index_keys=["notes", "profile"]  # Make these searchable
)

state.set("profile.name", "Alice")
state.set("profile.tier", "Gold")
state.append("notes", "Requested refund", metadata={"date": "2024-01-15"})
state.set("profile.tier", "Platinum")

# ✅ Data persists across restarts
# ✅ Full history available
# ✅ Semantic search works
# ✅ Complete audit trail
```

---

## Core Concepts

### 1. Event Sourcing: "Everything is a Story"

Every change you make becomes an **event** - a permanent record of what happened.

```python
state.set("profile.tier", "Gold")
# Creates an event: "At timestamp X, set profile.tier to Gold"
```

**Why this matters:**
- You can replay all events to reconstruct the current state
- You can see the history of any value
- You can "time travel" to see what state was at any point

### 2. Semantic Search: "Find by Meaning"

Instead of searching for exact words, you search by **meaning**.

```python
# Traditional search: Only finds exact matches
# "refund" won't find "reimbursement" or "money back"

# Semantic search: Finds related concepts
results = state.search("customer wants money back")
# Finds: "refund", "reimbursement", "return payment", etc.
```

**How it works:**
- EchoState converts your data into "embeddings" (mathematical representations of meaning)
- When you search, it finds similar meanings, not just exact words

### 3. Explicit Indexing: "You Control What's Searchable"

Not everything needs to be searchable. EchoState lets you choose:

```python
state = EchoState(
    index_keys=["notes", "decisions"]  # Only these are searchable
)

state.set("notes", "Important conversation")      # ✅ Searchable
state.set("internal_id", "ABC123")                 # ❌ Not searchable
```

**Why this matters:**
- Faster searches (less data to search)
- Lower costs (fewer embeddings to generate)
- Better results (only relevant data)

---

## Getting Started

### Installation

```bash
pip install echostate
```

### Your First EchoState Program

```python
from echostate import EchoState

# 1. Create a state instance
state = EchoState(
    name="my_app",
    persist="sqlite:///my_data.db",  # Where to save data
    index_keys=["notes"]              # What to make searchable
)

# 2. Store some data
state.set("user.name", "Alice")
state.append("notes", "User logged in")
state.append("notes", "User requested help")

# 3. Read data
name = state.get("user.name")
print(f"User: {name}")

# 4. Search semantically
results = state.search("user needs assistance", k=3)
for hit in results:
    print(f"Found: {hit.text} (relevance: {hit.score:.2f})")

# 5. See history
events = state.history("notes")
for event in events:
    print(f"{event.timestamp}: {event.operation} - {event.value}")

# 6. Clean up
state.close()
```

### Understanding the Output

When you run this, you'll see:
- **Current state**: What values exist now
- **Search results**: Relevant past events ranked by similarity
- **History**: Chronological list of all changes

---

## Common Use Cases

### Use Case 1: Customer Service Bot

**Problem:** Bot needs to remember conversations and find relevant past interactions.

```python
from echostate import EchoState

state = EchoState(
    persist="sqlite:///bot_memory.db",
    index_keys=["conversations", "customer_info"]
)

# Store conversation
conversation_id = "conv_123"
state.append(
    "conversations",
    "Customer asked about refund policy",
    metadata={"conversation_id": conversation_id, "customer_id": "cust_456"}
)

# Later: Search for similar conversations
results = state.search("refund questions", k=5)
for hit in results:
    print(f"Found conversation: {hit.text}")
    print(f"Customer: {hit.metadata.get('customer_id')}")
```

**Benefits:**
- Bot remembers past conversations
- Can find similar cases quickly
- Full audit trail for compliance

### Use Case 2: Research Assistant

**Problem:** Need to store research notes and find related information later.

```python
from echostate import EchoState

state = EchoState(
    persist="sqlite:///research.db",
    index_keys=["notes", "findings"]
)

# Add research notes
state.append("notes", "Quantum computing uses qubits instead of bits")
state.append("notes", "Qubits can be in superposition states")
state.append("findings", "Shor's algorithm can factor large numbers")

# Search for related concepts
results = state.search("how quantum computers work", k=5)
for hit in results:
    print(f"Related note: {hit.text}")
```

**Benefits:**
- Semantic search finds related concepts
- Can explore connections between ideas
- Full history of research process

### Use Case 3: Trading Bot

**Problem:** Need to track decisions and understand why trades were made.

```python
from echostate import EchoState

state = EchoState(
    persist="sqlite:///trading.db",
    index_keys=["decisions", "market_analysis"]
)

# Record decision context
state.append(
    "decisions",
    "Bought AAPL at $150 - strong earnings report",
    metadata={"action": "buy", "symbol": "AAPL", "price": 150}
)

# Later: Understand decision context
results = state.search("why did we buy AAPL", k=3)
for hit in results:
    print(f"Decision: {hit.text}")
    print(f"Context: {hit.metadata}")
```

**Benefits:**
- Audit trail for regulatory compliance
- Understand decision-making process
- Debug why certain trades were made

### Use Case 4: Personal Note-Taking App

**Problem:** Want to store notes and find them by meaning, not just keywords.

```python
from echostate import EchoState

state = EchoState(
    persist="sqlite:///notes.db",
    index_keys=["notes"]
)

# Add notes
state.append("notes", "Meeting with team about project timeline")
state.append("notes", "Need to finish documentation by Friday")
state.append("notes", "Discuss budget allocation in next meeting")

# Find notes about deadlines
results = state.search("things I need to finish soon", k=5)
for hit in results:
    print(f"Note: {hit.text}")
```

**Benefits:**
- Natural language search
- Find notes even if you don't remember exact words
- Full history of your notes

---

## API Reference

### Creating an EchoState Instance

```python
state = EchoState(
    name="my_state",                    # Optional: identifier
    persist="sqlite:///data.db",        # Database path (required for persistence)
    index_keys=["notes", "profile"],    # What to make searchable
    embedding_model="sentence-transformers/all-MiniLM-L6-v2",  # Optional: embedding model
    auto_load=True,                     # Load state on startup (default: True)
    lazy_index=False,                   # Defer indexing (default: False)
)
```

**Key Parameters:**
- `persist`: Where to save data. Use `None` for in-memory only (not recommended)
- `index_keys`: List of paths to make searchable. Only these will be indexed
- `auto_load`: If `True`, automatically loads state when created

### Storing Data

#### `set(path, value, metadata=None)`

Set a value at a path. Creates intermediate dictionaries automatically.

```python
# Simple value
state.set("user.name", "Alice")

# Nested path (creates intermediate dicts)
state.set("user.profile.tier", "Gold")

# With metadata (useful for filtering/searching)
state.set(
    "user.tier",
    "Platinum",
    metadata={"changed_by": "admin", "reason": "loyalty bonus"}
)
```

#### `append(path, item, metadata=None)`

Append to a list. Creates the list if it doesn't exist.

```python
# Append to a list
state.append("notes", "First note")
state.append("notes", "Second note")

# With metadata
state.append(
    "conversations",
    "Customer asked about refund",
    metadata={"session_id": "sess_123", "timestamp": "2024-01-15"}
)
```

#### `get(path, default=None)`

Get a value at a path.

```python
# Get value
name = state.get("user.name")

# With default
tier = state.get("user.tier", "Bronze")  # Returns "Bronze" if not found
```

#### `delete(path, metadata=None)`

Delete a value at a path.

```python
state.delete("user.old_field")
```

#### Dictionary-Style Access

For top-level keys only:

```python
# Set
state["status"] = "active"

# Get
status = state["status"]

# Delete
del state["status"]
```

**Note:** Nested dictionary access like `state["a"]["b"]["c"]` is not supported. Use `state.set("a.b.c", value)` instead.

### Searching

#### `search(query, k=5, filters=None)`

Search indexed data semantically.

```python
# Basic search
results = state.search("refund requests", k=5)

# With metadata filters
results = state.search(
    "customer complaints",
    k=10,
    filters={"priority": "high"}
)

# Process results
for hit in results:
    print(f"Score: {hit.score:.3f}")      # Similarity score (0-1)
    print(f"Path: {hit.path}")             # Where it was stored
    print(f"Text: {hit.text}")             # The indexed text
    print(f"Event ID: {hit.event_id}")     # Original event ID
    print(f"Metadata: {hit.metadata}")     # Event metadata
```

**Understanding Scores:**
- `1.0` = Perfect match
- `0.8-0.9` = Very similar
- `0.6-0.8` = Somewhat related
- `<0.6` = Weakly related

### History and Time Travel

#### `history(path=None, filters=None, limit=None)`

Get events from the event log.

```python
# All events
all_events = state.history()

# Events for a specific path
notes_events = state.history("notes")

# With filters
filtered_events = state.history(
    "notes",
    filters={"user_id": "u-42"},
    limit=100
)

# Process events
for event in notes_events:
    print(f"ID: {event.id}")
    print(f"Timestamp: {event.timestamp}")
    print(f"Operation: {event.operation}")
    print(f"Path: {event.path}")
    print(f"Value: {event.value}")
    print(f"Metadata: {event.metadata}")
```

#### `snapshot(at=None)`

Get state at a specific point in time.

```python
# Current state
current = state.snapshot()

# State at a specific event ID
past_state = state.snapshot(at=100)

# State at a timestamp (ISO format)
past_state = state.snapshot(at="2024-01-15T10:30:00Z")

# State at epoch milliseconds
past_state = state.snapshot(at=1705312200000)
```

### Index Management

#### `rebuild_index()`

Rebuild the entire semantic index from events. Useful when:
- Changing embedding models
- Index got corrupted
- Want to re-index everything

```python
# Rebuild index
state.rebuild_index()
```

#### `flush_index()`

Index pending events (only useful when `lazy_index=True`).

```python
# Create state with lazy indexing
state = EchoState(
    persist="db.db",
    index_keys=["notes"],
    lazy_index=True  # Don't index immediately
)

# Add data (not indexed yet)
state.append("notes", "Note 1")
state.append("notes", "Note 2")

# Now index everything
state.flush_index()
```

### Snapshots

#### `create_snapshot()`

Create a checkpoint to speed up future replays.

```python
# Manual snapshot
state.create_snapshot()

# Auto-snapshots (configured at creation)
state = EchoState(
    persist="db.db",
    auto_snapshot_every_n_events=1000,      # Snapshot every 1000 events
    auto_snapshot_every_seconds=3600        # Or every hour
)
```

---

## Best Practices

### 1. Choose Your Index Keys Wisely

Only index what you need to search:

```python
# ✅ Good: Index only searchable content
state = EchoState(
    index_keys=["notes", "conversations", "decisions"]
)

# ❌ Bad: Indexing everything wastes resources
state = EchoState(
    index_keys=["*"]  # Don't do this!
)
```

### 2. Use Metadata for Filtering

Metadata helps you filter and organize:

```python
# Store metadata with events
state.append(
    "notes",
    "Important note",
    metadata={
        "user_id": "u-42",
        "session_id": "sess_123",
        "priority": "high",
        "tags": ["urgent", "customer-service"]
    }
)

# Filter by metadata
results = state.search(
    "customer issues",
    filters={"priority": "high"}
)
```

### 3. Create Snapshots Periodically

Snapshots speed up loading:

```python
# After bulk operations
for i in range(1000):
    state.append("notes", f"Note {i}")

state.create_snapshot()  # Create checkpoint
```

### 4. Use Paths Consistently

Organize your data with consistent path structures:

```python
# ✅ Good: Consistent structure
state.set("users.alice.profile.tier", "Gold")
state.set("users.bob.profile.tier", "Silver")

# ❌ Bad: Inconsistent
state.set("alice_tier", "Gold")
state.set("user_bob_tier", "Silver")
```

### 5. Handle Errors Gracefully

```python
from echostate import EchoState, EchoStatePathError, EchoStateSerializationError

try:
    state.set("a.b.c", some_value)
except EchoStatePathError as e:
    print(f"Path error: {e}")
except EchoStateSerializationError as e:
    print(f"Can't serialize: {e}")
```

### 6. Close Connections

Always close when done:

```python
state = EchoState(persist="db.db")
try:
    # Your code here
    pass
finally:
    state.close()

# Or use context manager
with EchoState(persist="db.db") as state:
    # Your code here
    pass
```

---

## Troubleshooting

### Problem: "Database is locked"

**Cause:** Another process is using the database.

**Solution:**
- Close other connections
- Use single-process mode (v0.1 limitation)
- Wait for other operations to complete

### Problem: Search returns no results

**Possible causes:**
1. Path not in `index_keys`
2. No events matching the path
3. Embeddings not generated (check `lazy_index`)

**Solution:**
```python
# Check if path is indexed
print("notes" in state.index_keys)  # Should be True

# Rebuild index if needed
state.rebuild_index()

# Check if events exist
events = state.history("notes")
print(f"Found {len(events)} events")
```

### Problem: "Value is not JSON-serializable"

**Cause:** Trying to store non-serializable objects (e.g., file handles, functions).

**Solution:**
```python
# ❌ Bad: Can't store function
state.set("func", lambda x: x)

# ✅ Good: Store serializable data
state.set("func_name", "my_function")
state.set("func_args", [1, 2, 3])
```

### Problem: Slow searches

**Causes:**
- Too many indexed embeddings
- Large embedding model
- No snapshots (slow replay)

**Solutions:**
```python
# 1. Reduce index_keys
state = EchoState(index_keys=["notes"])  # Only index what you need

# 2. Use smaller model (faster, less accurate)
state = EchoState(
    embedding_model="sentence-transformers/all-MiniLM-L6-v2"  # Default, good balance
)

# 3. Create snapshots
state.create_snapshot()
```

### Problem: State not persisting

**Causes:**
- `persist=None` (in-memory only)
- Database path incorrect
- Not calling `close()`

**Solution:**
```python
# ✅ Always specify persist
state = EchoState(persist="sqlite:///data.db")

# ✅ Close when done
state.close()
```

---

## Next Steps

1. **Try the examples** - Run `examples/basic_usage.py`
2. **Read the implementation plan** - See `echo_state_implementation_plan.md` for technical details
3. **Experiment** - Build a small project using EchoState
4. **Join the community** - Share your use cases and feedback

---

## Summary

EchoState gives your applications:
- ✅ **Permanent memory** - Data survives restarts
- ✅ **Semantic search** - Find by meaning, not just keywords
- ✅ **Complete history** - See every change that happened
- ✅ **Auditability** - Prove what happened and when
- ✅ **Time travel** - See state at any point in time

**Start simple:**
1. Create an EchoState instance
2. Store some data with `set()` and `append()`
3. Search with `search()`
4. Explore history with `history()`

Happy coding! 🚀
