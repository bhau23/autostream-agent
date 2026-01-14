# 🔍 RAG (Retrieval-Augmented Generation) Explained

## What is RAG?

**RAG** = Retrieval-Augmented Generation

It's a technique that **enhances LLM responses** by first retrieving relevant information from a knowledge base, then using that information to generate accurate answers.

```
User Query → Search Knowledge Base → Get Relevant Docs → LLM + Context → Response
```

## Why Do We Need RAG?

### Problems with vanilla LLMs:
1. **Knowledge cutoff**: LLMs only know what they were trained on
2. **Hallucinations**: LLMs might make up information
3. **No custom data**: Can't answer questions about YOUR specific product

### RAG solves these by:
1. **Real-time retrieval**: Get current, accurate information
2. **Grounded responses**: Answers based on actual documents
3. **Custom knowledge**: Teach the LLM about your product

## How RAG Works (Step by Step)

### Phase 1: Indexing (One-time setup)

```
Documents → Chunking → Embedding → Vector Store
```

1. **Load Documents**
   - Read JSON, Markdown, PDF, etc.
   - Extract text content

2. **Chunk Documents**
   - Split into smaller pieces (500-1000 characters)
   - Overlap chunks to maintain context

3. **Create Embeddings**
   - Convert text to numerical vectors
   - Similar text = similar vectors

4. **Store in Vector Database**
   - FAISS, Pinecone, Chroma, etc.
   - Enables fast similarity search

### Phase 2: Retrieval (Every query)

```
User Query → Query Embedding → Similarity Search → Top K Documents
```

1. **Embed the Query**
   - Convert user question to vector

2. **Search Vector Store**
   - Find documents with similar embeddings

3. **Return Top K Results**
   - Usually 3-5 most relevant chunks

### Phase 3: Generation

```
System Prompt + Retrieved Context + User Query → LLM → Response
```

1. **Build Prompt**
   ```
   System: You are a helpful assistant. Use this context: {retrieved_docs}
   User: {user_question}
   ```

2. **Generate Response**
   - LLM uses context to answer accurately

## Our Implementation

### Document Loading (`rag_pipeline.py`)

```python
def load_json_documents(self, file_path):
    with open(file_path, 'r') as f:
        data = json.load(f)
    
    # Convert structured data to documents
    for plan in data['pricing_plans']:
        content = f"Plan: {plan['name']}\nPrice: {plan['price']}"
        documents.append(Document(page_content=content))
    
    return documents
```

### Text Splitting

```python
from langchain.text_splitter import RecursiveCharacterTextSplitter

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,      # Max characters per chunk
    chunk_overlap=50,    # Overlap between chunks
    separators=["\n\n", "\n", ". ", " "]  # Split priorities
)
```

### Embedding & Vector Store

```python
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import FAISS

# Create embeddings
embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")

# Create vector store
vector_store = FAISS.from_documents(documents, embeddings)
```

### Retrieval

```python
def retrieve(self, query, k=3):
    # Search for similar documents
    docs = self.vector_store.similarity_search(query, k=k)
    return docs
```

## Vector Similarity Explained

### What are Embeddings?

Embeddings are numerical representations of text where:
- Each word/sentence = vector of numbers
- Similar meaning = similar vectors
- Enables mathematical comparison

Example:
```
"pricing" → [0.2, 0.8, 0.1, 0.5, ...]
"cost"    → [0.21, 0.79, 0.12, 0.48, ...]  # Similar!
"weather" → [0.9, 0.1, 0.7, 0.2, ...]      # Different!
```

### Similarity Search

**Cosine Similarity** measures angle between vectors:
- 1.0 = identical
- 0.0 = unrelated
- -1.0 = opposite

FAISS uses **approximate nearest neighbor** search for speed.

## Knowledge Base Structure

Our knowledge base includes:

### 1. Structured Data (JSON)
```json
{
    "pricing_plans": [
        {
            "name": "Basic Plan",
            "price": "$29/month",
            "features": ["10 videos/month", "720p resolution"]
        }
    ]
}
```

### 2. Unstructured Data (Markdown)
```markdown
## Company Policies

### Refund Policy
No refunds after 7 days of purchase.
```

Both are converted to the same Document format for embedding.

## Interview Discussion Points

**Q: What is RAG and why did you use it?**

A: "RAG stands for Retrieval-Augmented Generation. I used it because the LLM doesn't know about AutoStream's specific pricing and policies. By first retrieving relevant information from our knowledge base, the agent can give accurate, up-to-date answers. This prevents hallucinations and ensures responses are grounded in actual product information."

**Q: How do embeddings work?**

A: "Embeddings convert text into numerical vectors where similar meanings are close together in vector space. When a user asks about 'cost', the embedding will be similar to our document about 'pricing', allowing us to find relevant information even if exact words don't match."

**Q: Why FAISS for vector storage?**

A: "FAISS (Facebook AI Similarity Search) is optimized for fast similarity search. For a small knowledge base like ours, it runs locally without external services. For production with larger datasets, I'd consider cloud solutions like Pinecone or managed Elasticsearch."

**Q: How do you handle chunk size?**

A: "I use 500 characters with 50 character overlap. This balance ensures:
1. Chunks are small enough to be specific
2. Large enough to retain context
3. Overlap prevents losing information at boundaries"

## Common RAG Pitfalls

1. **Chunks too large**: Retrieval becomes imprecise
2. **Chunks too small**: Context is lost
3. **Poor embeddings**: Wrong documents retrieved
4. **No overlap**: Information lost at chunk boundaries
5. **Wrong K value**: Too few = missing info, too many = noise

## Useful Resources

- [LangChain RAG Tutorial](https://python.langchain.com/docs/tutorials/rag/)
- [FAISS Documentation](https://faiss.ai/)
- [Embedding Models Comparison](https://huggingface.co/spaces/mteb/leaderboard)
