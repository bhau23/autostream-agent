# 📱 WhatsApp Integration Guide

This document explains how to integrate the AutoStream Agent with WhatsApp using Webhooks.

## Architecture Overview

```
┌──────────┐     ┌────────────┐     ┌──────────────┐     ┌──────────────┐
│ WhatsApp │────▶│ Meta Cloud │────▶│   Webhook    │────▶│  AutoStream  │
│   User   │     │    API     │     │   Server     │     │    Agent     │
└──────────┘     └────────────┘     └──────────────┘     └──────────────┘
      ▲                                    │
      │                                    │
      └────────────────────────────────────┘
                  Response
```

## Step-by-Step Implementation

### Step 1: Set Up Meta Business Account

1. Go to [Meta for Developers](https://developers.facebook.com/)
2. Create a Business account
3. Create a new App (Business type)
4. Add WhatsApp product to your app
5. Set up a test phone number

### Step 2: Configure Webhook

In Meta Developer Console:
1. Navigate to WhatsApp → Configuration
2. Set Webhook URL: `https://your-domain.com/webhook`
3. Set Verify Token: `your_secret_verify_token`
4. Subscribe to `messages` webhook field

### Step 3: Create Webhook Server

```python
# webhook_server.py
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import PlainTextResponse
import httpx
import os
from src.agent import AutoStreamAgent

app = FastAPI()

# Initialize agent
agent = AutoStreamAgent("knowledge_base")

# WhatsApp API configuration
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")


@app.get("/webhook")
async def verify_webhook(request: Request):
    """
    Webhook verification endpoint (required by Meta).
    Meta sends a GET request with a challenge to verify ownership.
    """
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")
    
    if mode == "subscribe" and token == VERIFY_TOKEN:
        print("Webhook verified!")
        return PlainTextResponse(challenge)
    
    raise HTTPException(status_code=403, detail="Verification failed")


@app.post("/webhook")
async def handle_message(request: Request):
    """
    Handle incoming WhatsApp messages.
    """
    data = await request.json()
    
    # Check if this is a message event
    if data.get("object") != "whatsapp_business_account":
        return {"status": "ignored"}
    
    # Extract message details
    try:
        entry = data["entry"][0]
        changes = entry["changes"][0]
        value = changes["value"]
        
        # Check if there are messages
        if "messages" not in value:
            return {"status": "no_message"}
        
        message = value["messages"][0]
        sender_id = message["from"]  # Phone number
        
        # Handle text messages only
        if message["type"] != "text":
            await send_whatsapp_message(
                sender_id, 
                "I can only process text messages at the moment."
            )
            return {"status": "non_text"}
        
        user_text = message["text"]["body"]
        
        # Get agent response (use sender_id as thread_id for memory)
        response = agent.chat(user_text, thread_id=sender_id)
        
        # Send response back via WhatsApp
        await send_whatsapp_message(sender_id, response)
        
        return {"status": "processed"}
        
    except Exception as e:
        print(f"Error processing message: {e}")
        return {"status": "error", "message": str(e)}


async def send_whatsapp_message(recipient_id: str, message: str):
    """
    Send a message via WhatsApp Cloud API.
    """
    url = f"https://graph.facebook.com/v18.0/{PHONE_NUMBER_ID}/messages"
    
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": recipient_id,
        "type": "text",
        "text": {"body": message}
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=payload, headers=headers)
        response.raise_for_status()
        return response.json()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

### Step 4: Environment Variables

```bash
# .env for WhatsApp integration
WHATSAPP_TOKEN=your_whatsapp_access_token
PHONE_NUMBER_ID=your_phone_number_id
VERIFY_TOKEN=your_custom_verify_token
GOOGLE_API_KEY=your_google_api_key
```

### Step 5: Deploy to Cloud

#### Option A: AWS (Recommended)
```bash
# Using AWS Elastic Beanstalk
pip install awsebcli
eb init -p python-3.9 autostream-webhook
eb create autostream-prod
```

#### Option B: Google Cloud Run
```bash
# Build and deploy
gcloud run deploy autostream-webhook \
  --source . \
  --region us-central1 \
  --allow-unauthenticated
```

#### Option C: Local Testing with ngrok
```bash
# Install ngrok
# Start webhook server
python webhook_server.py

# In another terminal, expose with ngrok
ngrok http 8000
# Use the ngrok URL as your webhook URL in Meta console
```

### Step 6: Test the Integration

1. Send a message to your WhatsApp Business number
2. Check webhook server logs
3. Verify response is received

## Key Considerations

### 1. Session Management

Using the sender's phone number as `thread_id`:
```python
response = agent.chat(user_text, thread_id=sender_id)
```

This ensures:
- Each user has their own conversation memory
- Lead capture state is maintained per user
- Memory persists across messages

### 2. Scalability

For production, replace in-memory storage:

```python
# Use Redis for session state
import redis

redis_client = redis.Redis(host='localhost', port=6379)

def get_session_state(phone_number):
    state = redis_client.get(f"session:{phone_number}")
    return json.loads(state) if state else {}

def save_session_state(phone_number, state):
    redis_client.setex(
        f"session:{phone_number}",
        3600,  # 1 hour TTL
        json.dumps(state)
    )
```

### 3. Rate Limiting

WhatsApp has rate limits:
- 80 messages/second for business accounts
- Implement queuing for high traffic

```python
from asyncio import Queue

message_queue = Queue()

async def process_queue():
    while True:
        message = await message_queue.get()
        await send_whatsapp_message(*message)
        await asyncio.sleep(0.02)  # 50 msg/sec max
```

### 4. Error Handling

```python
@app.post("/webhook")
async def handle_message(request: Request):
    try:
        # ... process message
    except Exception as e:
        # Log error for debugging
        logger.error(f"Error: {e}")
        
        # Notify user gracefully
        await send_whatsapp_message(
            sender_id,
            "I'm having trouble processing your request. Please try again."
        )
```

### 5. Message Templates

For lead capture confirmation:
```python
# Pre-approved message template
template_message = {
    "messaging_product": "whatsapp",
    "to": recipient_id,
    "type": "template",
    "template": {
        "name": "lead_confirmation",
        "language": {"code": "en"},
        "components": [
            {
                "type": "body",
                "parameters": [
                    {"type": "text", "text": lead_name},
                    {"type": "text", "text": plan_name}
                ]
            }
        ]
    }
}
```

## Interview Discussion Points

**Q: How would you deploy this agent to WhatsApp?**

A: "I would use Meta's WhatsApp Cloud API with a webhook server. The flow is:
1. User sends message to WhatsApp
2. Meta forwards it to my webhook URL
3. My server extracts the message and sender ID
4. I pass it to the AutoStream agent using sender ID as thread_id
5. The response is sent back via WhatsApp's send message API

For production, I'd deploy on AWS/GCP with Redis for session state and implement proper error handling and rate limiting."

**Q: How do you handle multiple users simultaneously?**

A: "Each user's phone number serves as a unique thread_id. LangGraph's MemorySaver maintains separate conversation states. For scalability, I'd move from in-memory to Redis storage, allowing horizontal scaling across multiple server instances."

**Q: What about message delivery guarantees?**

A: "WhatsApp provides delivery and read receipts. I'd implement:
1. Acknowledgment of received webhooks (return 200 quickly)
2. Background processing of messages
3. Retry logic for failed sends
4. Dead letter queue for undeliverable messages"

## Complete File Structure for WhatsApp

```
autostream-whatsapp/
├── webhook_server.py      # FastAPI webhook handler
├── requirements.txt       # Add fastapi, uvicorn, httpx
├── Dockerfile            # For containerized deployment
├── .env                  # Environment variables
└── src/                  # Existing agent code
```

## Additional Requirements

Add to `requirements.txt`:
```
fastapi>=0.100.0
uvicorn>=0.22.0
httpx>=0.24.0
redis>=4.5.0  # For production session storage
```
