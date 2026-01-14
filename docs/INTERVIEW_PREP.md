# 🎓 Interview Preparation Guide

## Quick Reference for Common Questions

### 1. "Tell me about this project"

**Answer Template**:
"I built a conversational AI agent for AutoStream, a video editing SaaS. The agent handles three main capabilities:

1. **Intent Detection** - Classifies user messages as greetings, product inquiries, or high-intent leads
2. **RAG-based Q&A** - Retrieves accurate pricing and feature information from a knowledge base
3. **Lead Capture** - Collects user details and triggers a mock CRM API

I used LangGraph for state management because it provides explicit control over conversation flow and built-in memory persistence."

---

### 2. "Why did you choose LangGraph over AutoGen?"

**Key Points**:
- LangGraph: Graph-based state machine, explicit workflow control
- AutoGen: Multi-agent collaboration, more autonomous
- **For this use case**: Needed deterministic flow (classify → retrieve → respond)
- State management with TypedDict is type-safe
- Built-in checkpointing handles memory automatically

---

### 3. "How does RAG work in your system?"

**Explain the flow**:
1. **Indexing**: Load JSON/Markdown → Chunk text → Create embeddings → Store in FAISS
2. **Retrieval**: User query → Embed query → Similarity search → Return top 3 docs
3. **Generation**: Context + Query → LLM → Accurate response

**Why RAG?**: LLM doesn't know AutoStream's specific pricing. RAG ensures accurate, grounded answers.

---

### 4. "How do you handle memory across turns?"

**Answer**:
- LangGraph's `MemorySaver` checkpointer
- Each conversation has a `thread_id`
- State (messages, lead info) persisted after each turn
- Restored automatically on next invocation
- Supports 5-6+ turn conversations

---

### 5. "Explain the lead capture workflow"

**Flow**:
1. Detect HIGH_INTENT from user message
2. Enter capture mode (`is_capturing = True`)
3. Ask for name → Wait for response
4. Ask for email → Wait for response
5. Ask for platform → Wait for response
6. When all three collected → Call `mock_lead_capture()`
7. Confirm to user, reset state

**Important**: Tool only triggers when ALL fields collected (not prematurely)

---

### 6. "How would you deploy this to WhatsApp?"

**Architecture**:
```
WhatsApp → Meta Cloud API → Webhook Server → Agent → Response → WhatsApp
```

**Key Points**:
- Use Meta's WhatsApp Cloud API
- Create webhook endpoint (FastAPI/Flask)
- Use phone number as thread_id for session management
- Deploy on AWS/GCP with Redis for state
- Handle rate limiting and error recovery

---

### 7. "What would you improve for production?"

**Mention**:
1. **Database**: Replace JSON with PostgreSQL for knowledge base
2. **Vector DB**: Pinecone/Weaviate instead of local FAISS
3. **Caching**: Redis for session state and response caching
4. **Monitoring**: Add logging, metrics, error tracking
5. **Security**: API key rotation, input validation, rate limiting
6. **Testing**: Unit tests, integration tests, load testing
7. **CI/CD**: Automated deployment pipeline

---

### 8. "What challenges did you face?"

**Good answers**:
- "Intent classification edge cases - handled by including conversation history"
- "Lead info extraction from natural language - used regex + context clues"
- "State management complexity - LangGraph's typed state helped"
- "RAG chunk sizing - experimented with 300-1000 char chunks"

---

## Code Walkthrough Points

### When explaining `agent.py`:
1. Start with state schema (TypedDict)
2. Explain graph building (_build_graph)
3. Walk through node functions
4. Show conditional routing logic
5. Highlight memory integration

### When explaining `rag_pipeline.py`:
1. Document loading (JSON vs Markdown)
2. Text splitting strategy
3. Embedding creation
4. Vector store initialization
5. Retrieval method

### When explaining `intent_classifier.py`:
1. Prompt engineering for classification
2. Why LLM over keywords
3. Confidence scoring
4. Fallback mechanism

---

## Potential Follow-up Questions

**Q**: "What if the knowledge base grows very large?"
**A**: "I'd migrate from FAISS to a managed solution like Pinecone with pagination and metadata filtering."

**Q**: "How do you handle multiple languages?"
**A**: "Gemini supports multilingual, but I'd add language detection and potentially separate knowledge bases."

**Q**: "What about conversation timeouts?"
**A**: "Add TTL to sessions, prompt user if idle, gracefully reset state after timeout."

**Q**: "How do you ensure the agent doesn't hallucinate?"
**A**: "RAG grounds responses in actual documents. System prompt instructs 'only answer from context'."

---

## Demonstrate Your Understanding

**Show you understand trade-offs**:
- "I chose Gemini 1.5 Flash for cost-efficiency, but GPT-4 would give better reasoning"
- "FAISS is great for local dev, Pinecone for production scale"
- "LLM classification is slower but more accurate than keyword matching"

**Show production thinking**:
- "In production, I'd add retry logic and circuit breakers"
- "Session state should persist to Redis, not memory"
- "Would need proper API authentication for the webhook"

---

## Key Metrics to Mention

If asked about measuring success:
- **Intent accuracy**: % correctly classified intents
- **Lead conversion**: % of high-intent users who complete signup
- **Response relevance**: RAG retrieval precision
- **Latency**: Response time per message
- **Memory retention**: Accuracy over multi-turn conversations
