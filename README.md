# AutoStream AI Agent 🎬

A Conversational AI Agent for AutoStream - an AI-powered video editing SaaS platform for content creators. Built as part of the ServiceHive Inflx Social-to-Lead Agentic Workflow project.

## 🌟 Features

- **Intent Detection**: Automatically classifies user messages into greeting, product inquiry, or high-intent lead
- **RAG-Powered Knowledge Retrieval**: Answers questions using a local knowledge base about pricing, features, and policies
- **Lead Capture Workflow**: Collects user information (name, email, platform) and triggers mock API when complete
- **Persistent Memory**: Maintains conversation context across 5-6+ turns using LangGraph state management

## 📁 Project Structure

```
ServiceHive/
├── main.py                    # Main entry point - CLI chatbot
├── requirements.txt           # Python dependencies
├── .env.example              # Environment variables template
├── knowledge_base/           # RAG knowledge base files
│   ├── autostream_data.json  # Structured product data
│   └── autostream_info.md    # Markdown documentation
├── src/                      # Source code
│   ├── __init__.py          # Package exports
│   ├── agent.py             # Main LangGraph agent
│   ├── intent_classifier.py # Intent detection module
│   ├── rag_pipeline.py      # RAG implementation
│   ├── tools.py             # Lead capture tools
│   └── config.py            # Configuration management
└── docs/                     # Documentation & study notes
    ├── ARCHITECTURE.md       # Architecture explanation
    ├── LANGGRAPH_NOTES.md   # LangGraph study notes
    ├── RAG_EXPLAINED.md     # RAG concept explanation
    └── WHATSAPP_INTEGRATION.md # WhatsApp deployment guide
```

## 🚀 How to Run Locally

### Prerequisites

- Python 3.9 or higher
- Google API Key (for Gemini model)

### Step 1: Clone the Repository

```bash
git clone https://github.com/yourusername/autostream-agent.git
cd autostream-agent
```

### Step 2: Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment

```bash
# Copy the example env file
cp .env.example .env

# Edit .env and add your Google API key
# GOOGLE_API_KEY=your_api_key_here
```

Get your Google API key from: https://makersuite.google.com/app/apikey

### Step 5: Run the Agent

```bash
python main.py
```

## 💬 Sample Conversation Flow

```
You: Hi, tell me about your pricing.

AutoStream: Hello! I'd be happy to tell you about our pricing plans!

We have two plans designed for content creators:

**Basic Plan - $29/month**
- 10 videos per month
- 720p resolution
- Basic templates & email support

**Pro Plan - $79/month**
- Unlimited videos
- 4K resolution
- AI-powered captions
- 24/7 priority support

Which plan interests you?

You: That sounds good, I want to try the Pro plan for my YouTube channel.

AutoStream: That's great! The Pro plan is perfect for YouTube creators. 
To get you started, I'll need a few details. What's your name?

You: John Smith

AutoStream: Nice to meet you, John! What email address should we use 
for your account?

You: john@example.com

AutoStream: Thanks John! I've captured your information:
- Name: John Smith
- Email: john@example.com
- Platform: YouTube

✅ Lead captured successfully! Our team will reach out shortly to help 
you get started with the Pro plan.
```

## 🏗️ Architecture Explanation (~200 words)

### Why LangGraph?

I chose **LangGraph** over AutoGen for several reasons:

1. **State Management**: LangGraph provides a graph-based state machine that perfectly models our conversation flow (greeting → inquiry → lead capture). Each node handles a specific responsibility, making the code modular and testable.

2. **Built-in Memory**: LangGraph's `MemorySaver` checkpointer maintains conversation history across turns without manual session management.

3. **Conditional Routing**: The workflow naturally branches based on user intent - greetings skip RAG lookup, while inquiries trigger retrieval.

### State Management

The agent uses a `TypedDict` state schema with:
- `messages`: Conversation history (persisted via checkpointer)
- `current_intent`: Classified intent of latest message
- `lead_state`: Tracks collected lead information
- `context`: Retrieved RAG context

State flows through four nodes:
1. **classify_intent** - Detects user intent using LLM
2. **retrieve_context** - Fetches relevant KB documents via FAISS
3. **capture_lead** - Manages lead collection workflow
4. **generate_response** - Produces contextual responses

The graph ensures proper sequencing: intent detection always runs first, then conditionally routes to retrieval or lead capture before generating a response.

## 📱 WhatsApp Integration (Webhook Approach)

To deploy this agent on WhatsApp, I would use the following approach:

### Architecture Overview

```
[WhatsApp] → [Meta Cloud API] → [Webhook Server] → [AutoStream Agent] → [Response]
```

### Implementation Steps

1. **Set up Meta Business Account**
   - Create a Meta Business account and WhatsApp Business API app
   - Configure webhook URL for incoming messages

2. **Create Webhook Server (Flask/FastAPI)**
   ```python
   @app.post("/webhook")
   async def webhook(request: Request):
       data = await request.json()
       
       # Extract message and sender
       message = data['entry'][0]['changes'][0]['value']['messages'][0]
       sender_id = message['from']
       text = message['text']['body']
       
       # Get agent response
       response = agent.chat(text, thread_id=sender_id)
       
       # Send response via WhatsApp API
       await send_whatsapp_message(sender_id, response)
   ```

3. **Message Handling**
   - Use sender's phone number as `thread_id` for session persistence
   - Store conversation state in Redis/database for scalability

4. **Deployment**
   - Deploy webhook server on AWS/GCP/Azure
   - Use ngrok for local testing
   - Configure SSL certificate (required by Meta)

## 🎬 Demo Video

Watch the full demo showing the agent in action:

**[📹 Demo Video - Google Drive](https://drive.google.com/file/d/1XatbicyNKjYc0UKZZUS6mF9cHodAENFf/view?usp=sharing)**

The video demonstrates:
1. Agent answering pricing questions using RAG
2. Intent detection (greeting → inquiry → high-intent)
3. Lead capture workflow (collecting name, email, platform)
4. Successful `mock_lead_capture()` tool execution

## 📚 Additional Documentation

- [Architecture Deep Dive](docs/ARCHITECTURE.md)
- [LangGraph Study Notes](docs/LANGGRAPH_NOTES.md)
- [RAG Concept Explained](docs/RAG_EXPLAINED.md)
- [WhatsApp Integration Guide](docs/WHATSAPP_INTEGRATION.md)

## 🧪 Testing

Run the agent and try these test scenarios:

1. **Greeting Test**: "Hi there!"
2. **Pricing Inquiry**: "What are your pricing plans?"
3. **Feature Question**: "Does AutoStream support AI captions?"
4. **High Intent**: "I want to sign up for the Pro plan"
5. **Lead Capture**: Provide name, email, and platform

## 🛠️ Technologies Used

- **Python 3.9+** - Core language
- **LangChain** - LLM framework
- **LangGraph** - State management & workflows
- **Gemini 1.5 Flash** - LLM model
- **FAISS** - Vector similarity search
- **Google Generative AI** - Embeddings

## 📝 License

This project is created for educational purposes as part of a machine learning internship assignment.

---

Built with ❤️ for ServiceHive Inflx
