"""Basic usage example for EchoState."""

from echostate import EchoState


def main():
    # Create a state instance
    state = EchoState(
        name="example_state",
        persist="sqlite:///example.db",
        index_keys=["notes", "profile"],
    )

    # Write state
    state.set("profile.tier", "Gold", metadata={"user_id": "u-42"})
    state.set("profile.name", "Alice")
    state.append("notes", "Customer requested refund", metadata={"trace_id": "t-123"})
    state.append("notes", "Refund processed successfully", metadata={"trace_id": "t-124"})

    # Read state
    tier = state.get("profile.tier")
    print(f"Profile tier: {tier}")

    # Semantic search
    print("\nSearching for 'refund':")
    results = state.search("refund", k=5)
    for hit in results:
        print(f"  - {hit.path}: {hit.text} (score: {hit.score:.3f})")

    # Inspect history
    print("\nHistory of 'notes':")
    events = state.history("notes", limit=10)
    for event in events:
        print(f"  - Event {event.id}: {event.operation} at {event.path}")

    # Create snapshot
    state.create_snapshot()

    # Dictionary-style access
    state["status"] = "active"
    print(f"\nStatus: {state['status']}")

    # Clean up
    state.close()
    print("\nDone!")


if __name__ == "__main__":
    main()
