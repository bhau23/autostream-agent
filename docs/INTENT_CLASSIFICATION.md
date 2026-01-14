# 🎯 Intent Classification Explained

## What is Intent Classification?

Intent classification is the process of **identifying the purpose** behind a user's message. In conversational AI, understanding intent is crucial for providing relevant responses.

## Our Three Intent Categories

### 1. GREETING
**Definition**: Casual conversation starters, small talk, or acknowledgments

**Examples**:
- "Hi there!"
- "Hello"
- "Good morning"
- "How are you?"

**Agent Response**: Friendly greeting, offer to help

### 2. INQUIRY
**Definition**: Questions about products, pricing, features, or policies

**Examples**:
- "What are your pricing plans?"
- "Do you support 4K video?"
- "What's your refund policy?"
- "Tell me about the Pro plan"

**Agent Response**: Retrieve info from RAG, provide detailed answer

### 3. HIGH_INTENT
**Definition**: User shows readiness to purchase, sign up, or take action

**Examples**:
- "I want to sign up for Pro"
- "Let me try the Basic plan"
- "I'm ready to get started"
- "Sign me up!"

**Agent Response**: Start lead capture workflow

## How We Classify Intent

### LLM-Based Classification

We use the LLM itself to classify intent:

```python
prompt = """Analyze the user's message and classify it into ONE of these categories:

1. GREETING - Casual greetings, hello, hi, small talk
2. INQUIRY - Questions about products, pricing, features
3. HIGH_INTENT - User shows readiness to purchase or sign up

User Message: {message}

Respond with ONLY one word: GREETING, INQUIRY, or HIGH_INTENT"""
```

**Why LLM over keywords?**
- Understands context: "I'm ready" alone means nothing, but "I'm ready to sign up" is HIGH_INTENT
- Handles variations: "gimme the Pro plan" = HIGH_INTENT
- Considers conversation history

### Fallback: Keyword-Based

For speed or when LLM is unavailable:

```python
high_intent_keywords = ["sign up", "subscribe", "purchase", "buy", "get started"]
greeting_keywords = ["hi", "hello", "hey", "good morning"]

for keyword in high_intent_keywords:
    if keyword in message.lower():
        return Intent.HIGH_INTENT
```

## Conversation Context Matters

Intent can change based on context:

**Turn 1**: "What's the Pro plan?" → INQUIRY
**Turn 2**: "Sounds good, I'll take it" → HIGH_INTENT

That's why we pass conversation history to the classifier:

```python
history = "\n".join([
    f"User: What's the Pro plan?",
    f"Agent: The Pro plan costs $79/month with unlimited videos..."
])

# Now "I'll take it" is clearly HIGH_INTENT given context
```

## Implementation Details

```python
class IntentClassifier:
    def classify(self, message: str, conversation_history: str) -> Tuple[Intent, float]:
        # Build prompt with context
        prompt = self.classification_prompt.format(
            message=message,
            conversation_history=conversation_history
        )
        
        # Get LLM classification
        response = self.llm.invoke(prompt)
        result = response.content.strip().upper()
        
        # Map to enum
        intent_map = {
            "GREETING": Intent.GREETING,
            "INQUIRY": Intent.INQUIRY,
            "HIGH_INTENT": Intent.HIGH_INTENT
        }
        
        return intent_map.get(result, Intent.UNKNOWN), confidence
```

## Edge Cases

### Mixed Intent
**Message**: "Hi! I want to know about pricing and maybe sign up"

This has GREETING + INQUIRY + potential HIGH_INTENT. We prioritize:
1. HIGH_INTENT (most valuable for business)
2. INQUIRY (user needs info)
3. GREETING (just pleasantries)

### Ambiguous Messages
**Message**: "OK"

Could mean anything. We use context:
- After pricing info → potential interest (INQUIRY follow-up)
- After asking for name → user providing info

### Negative Intent
**Message**: "No thanks, I'm not interested"

Not a valid lead - don't force into HIGH_INTENT. Our classifier handles this by looking at actual purchase/signup language.

## Interview Discussion Points

**Q: How do you handle intent classification?**

A: "I use the LLM itself to classify intent into three categories: greeting, inquiry, or high-intent. The LLM receives both the current message and recent conversation history for context. This is more robust than keyword matching because it understands variations like 'gimme that plan' or 'sounds good, I'm in'."

**Q: Why not use a separate classification model?**

A: "For a production system, you could train a dedicated classifier (like BERT fine-tuned on intent data) for faster, cheaper inference. But using the same LLM keeps the system simple and handles edge cases well. It's a trade-off between cost/latency and accuracy/simplicity."

**Q: How do you handle ambiguous intents?**

A: "When intent is unclear, I default to INQUIRY so the agent provides helpful information. The classification also considers conversation history - 'yes' after a sign-up question is different from 'yes' after a greeting."
