# 📚 LangGraph Study Notes

## What is LangGraph?

LangGraph is a library from LangChain for building **stateful, multi-step applications** with LLMs. It models your application as a **graph** where:
- **Nodes** = Functions that process state
- **Edges** = Transitions between nodes
- **State** = Data passed through the graph

## Why LangGraph over AutoGen?

| Feature | LangGraph | AutoGen |
|---------|-----------|---------|
| **Control Flow** | Explicit graph definition | Agent-based autonomy |
| **State Management** | Built-in TypedDict state | Custom implementation |
| **Debugging** | Clear node-by-node execution | Agent interactions harder to trace |
| **Memory** | MemorySaver checkpointer | Manual session handling |
| **Use Case** | Structured workflows | Multi-agent collaboration |

**For this project**, LangGraph was better because:
1. The workflow is well-defined (classify → retrieve → respond)
2. We need explicit control over when lead capture triggers
3. State management is critical for multi-turn conversations

## Core Concepts

### 1. StateGraph
```python
from langgraph.graph import StateGraph

# Define state schema
class MyState(TypedDict):
    messages: List[str]
    data: dict

# Create graph
workflow = StateGraph(MyState)
```

### 2. Nodes
Nodes are functions that take state and return updated state:
```python
def my_node(state: MyState) -> MyState:
    # Process something
    state["data"]["processed"] = True
    return state

workflow.add_node("my_node", my_node)
```

### 3. Edges
Edges define the flow between nodes:
```python
# Simple edge
workflow.add_edge("node_a", "node_b")

# Conditional edge
workflow.add_conditional_edges(
    "classifier",
    routing_function,
    {
        "path_a": "node_a",
        "path_b": "node_b"
    }
)
```

### 4. Entry Point & End
```python
workflow.set_entry_point("first_node")
workflow.add_edge("last_node", END)
```

### 5. Compilation & Memory
```python
from langgraph.checkpoint.memory import MemorySaver

memory = MemorySaver()
app = workflow.compile(checkpointer=memory)

# Invoke with thread_id for memory
result = app.invoke(
    initial_state,
    {"configurable": {"thread_id": "user_123"}}
)
```

## How State Flows

```
Input State → Node 1 → Updated State → Node 2 → Updated State → ... → Final State
```

Each node receives the current state and returns an updated version. The graph manages passing state between nodes.

## Our Agent's Graph

```python
# Nodes
workflow.add_node("classify_intent", self._classify_intent)
workflow.add_node("retrieve_context", self._retrieve_context)
workflow.add_node("generate_response", self._generate_response)
workflow.add_node("capture_lead", self._capture_lead)

# Entry point
workflow.set_entry_point("classify_intent")

# Conditional routing after classification
workflow.add_conditional_edges(
    "classify_intent",
    self._route_by_intent,
    {
        "retrieve": "retrieve_context",
        "capture": "capture_lead",
        "respond": "generate_response"
    }
)

# All paths lead to response generation
workflow.add_edge("retrieve_context", "generate_response")
workflow.add_edge("capture_lead", "generate_response")
workflow.add_edge("generate_response", END)
```

## Memory & Persistence

### How MemorySaver Works
- Stores state after each invocation
- Uses `thread_id` to separate conversations
- Automatically restores state on next call

```python
# First call - creates new thread
result1 = app.invoke(state, {"configurable": {"thread_id": "user_123"}})

# Second call - continues from previous state
result2 = app.invoke(new_state, {"configurable": {"thread_id": "user_123"}})
```

### Getting Previous State
```python
current_state = app.get_state({"configurable": {"thread_id": "user_123"}})
messages = current_state.values.get("messages", [])
```

## Common Patterns

### 1. Intent-Based Routing
```python
def route_by_intent(state):
    intent = state["intent"]
    if intent == "question":
        return "answer_node"
    elif intent == "action":
        return "action_node"
    return "default_node"
```

### 2. Loop Until Complete
```python
def check_complete(state):
    if state["is_complete"]:
        return "end_node"
    return "continue_node"
```

### 3. Multi-Step Collection
```python
def collect_info(state):
    if not state.get("name"):
        return "ask_name"
    elif not state.get("email"):
        return "ask_email"
    return "complete"
```

## Interview Tips

**Q: Why did you choose LangGraph?**

A: "I chose LangGraph because it provides explicit control over conversation flow through a graph-based state machine. Unlike AutoGen which focuses on autonomous agent collaboration, LangGraph lets me define exact paths for each user intent. The built-in checkpointing system also made memory management straightforward - I just needed to provide a thread_id and LangGraph handled persisting conversation state."

**Q: How does state management work?**

A: "State in LangGraph is defined using TypedDict for type safety. Each node receives the current state, modifies it, and returns the updated state. The graph passes this state between nodes automatically. For persistence across API calls, I use MemorySaver as a checkpointer - it saves state after each invocation and restores it based on thread_id."

**Q: What happens when you call `invoke()`?**

A: "When I call invoke(), LangGraph:
1. Loads any existing state for the thread_id
2. Merges with the input state
3. Executes the entry point node
4. Follows edges (conditional or direct) to the next node
5. Continues until reaching END
6. Saves the final state to the checkpointer
7. Returns the final state"

## Useful Resources

- [LangGraph Documentation](https://python.langchain.com/docs/langgraph)
- [LangGraph GitHub](https://github.com/langchain-ai/langgraph)
- [State Machine Concepts](https://en.wikipedia.org/wiki/Finite-state_machine)
