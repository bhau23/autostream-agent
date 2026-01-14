# 🏗️ Architecture Deep Dive

This document explains the architecture decisions and design patterns used in the AutoStream Agent.

## Overview

The AutoStream Agent follows a **modular architecture** with clear separation of concerns:

```
┌─────────────────────────────────────────────────────────────────┐
│                         main.py                                  │
│                    (CLI Interface)                               │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      AutoStreamAgent                             │
│                    (Orchestrator)                                │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   Intent     │  │    RAG       │  │    Lead      │          │
│  │  Classifier  │  │  Pipeline    │  │   Capture    │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      LangGraph State                             │
│         (Messages, Intent, Context, Lead State)                  │
└─────────────────────────────────────────────────────────────────┘
```

## Component Responsibilities

### 1. Main Entry Point (`main.py`)
- Handles CLI input/output
- Manages the conversation loop
- Initializes the agent
- Processes special commands (quit, reset)

### 2. Agent (`agent.py`)
- **Central orchestrator** of all components
- Builds and manages the LangGraph workflow
- Coordinates between intent classification, RAG, and lead capture
- Generates contextual responses

### 3. Intent Classifier (`intent_classifier.py`)
- Uses LLM to classify user messages
- Outputs one of: GREETING, INQUIRY, HIGH_INTENT
- Considers conversation history for context

### 4. RAG Pipeline (`rag_pipeline.py`)
- Loads knowledge base from JSON/Markdown files
- Creates vector embeddings using Google's embedding model
- Stores embeddings in FAISS vector store
- Retrieves relevant documents for queries

### 5. Lead Capture Tools (`tools.py`)
- Manages lead capture state
- Extracts information from user messages
- Executes mock API when all fields collected

## LangGraph Workflow

```
        ┌───────────────┐
        │     START     │
        └───────┬───────┘
                │
                ▼
        ┌───────────────┐
        │   Classify    │
        │    Intent     │
        └───────┬───────┘
                │
        ┌───────┴───────┐
        │   Route by    │
        │    Intent     │
        └───┬───┬───┬───┘
            │   │   │
    ┌───────┘   │   └───────┐
    ▼           ▼           ▼
┌───────┐  ┌───────┐  ┌───────┐
│Retrieve│  │Capture│  │(Direct)│
│Context │  │ Lead  │  │        │
└───┬───┘  └───┬───┘  └───┬───┘
    │          │          │
    └──────────┴──────────┘
               │
               ▼
        ┌───────────────┐
        │   Generate    │
        │   Response    │
        └───────┬───────┘
                │
                ▼
        ┌───────────────┐
        │      END      │
        └───────────────┘
```

## State Schema

```python
class AgentState(TypedDict):
    messages: List[dict]      # Conversation history
    current_intent: str       # GREETING, INQUIRY, HIGH_INTENT
    lead_state: dict          # Name, email, platform, is_complete
    context: str              # Retrieved RAG context
    should_end: bool          # Flag for conversation end
```

## Design Patterns Used

### 1. **Singleton Pattern**
The RAG pipeline uses a singleton to avoid reinitializing embeddings:
```python
_rag_pipeline: Optional[RAGPipeline] = None

def get_rag_pipeline(path):
    global _rag_pipeline
    if _rag_pipeline is None:
        _rag_pipeline = RAGPipeline(path)
    return _rag_pipeline
```

### 2. **State Pattern**
Lead capture uses explicit state tracking:
- `is_capturing`: Are we collecting lead info?
- `is_complete`: Do we have all fields?
- `missing_fields`: What's still needed?

### 3. **Strategy Pattern**
Intent-based routing determines which strategy to use:
- GREETING → Direct response
- INQUIRY → RAG retrieval → Response
- HIGH_INTENT → Lead capture → Response

## Why This Architecture?

1. **Modularity**: Each component can be tested/modified independently
2. **Scalability**: Easy to add new intents or tools
3. **Maintainability**: Clear separation makes debugging easier
4. **Extensibility**: Can plug in different LLMs or vector stores

## Interview Discussion Points

When asked about architecture, emphasize:

1. **"I used a graph-based workflow because..."**
   - Conversations aren't linear - they branch based on intent
   - State machines are perfect for modeling multi-step processes
   - LangGraph provides built-in checkpointing for memory

2. **"The modular design allows..."**
   - Independent testing of each component
   - Easy swapping of LLM providers
   - Clear debugging and logging

3. **"For production, I would add..."**
   - Database persistence instead of file storage
   - Redis for session state
   - Proper error handling and retry logic
   - Monitoring and analytics
