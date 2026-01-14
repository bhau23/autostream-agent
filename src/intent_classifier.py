"""
Intent Detection Module for AutoStream Agent

This module classifies user messages into different intent categories:
1. GREETING - Casual greetings and small talk
2. INQUIRY - Product or pricing questions
3. HIGH_INTENT - User ready to sign up or purchase
"""

from enum import Enum
from typing import Tuple
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate


class Intent(Enum):
    """
    Enum representing different user intents.
    """
    GREETING = "greeting"
    INQUIRY = "inquiry"  
    HIGH_INTENT = "high_intent"
    UNKNOWN = "unknown"


class IntentClassifier:
    """
    Classifies user messages into predefined intent categories.
    
    Uses an LLM to analyze the message and determine the most likely intent.
    This is more robust than keyword-based classification as it understands
    context and nuance.
    """
    
    def __init__(self):
        """Initialize the intent classifier with LLM."""
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            temperature=0  # Low temperature for consistent classification
        )
        
        self.classification_prompt = PromptTemplate(
            input_variables=["message", "conversation_history"],
            template="""You are an intent classification system for AutoStream, a video editing SaaS company.

Analyze the user's message and classify it into ONE of these categories:

1. GREETING - Casual greetings, hello, hi, small talk, asking how the bot is
2. INQUIRY - Questions about products, pricing, features, policies, capabilities, comparisons
3. HIGH_INTENT - User shows readiness to purchase, sign up, start trial, or explicitly wants to try/buy a plan

IMPORTANT RULES:
- If user mentions they want to "try", "sign up", "purchase", "buy", "get started", "subscribe" -> HIGH_INTENT
- If user says things like "sounds good, I want the Pro plan" or "I'm interested in signing up" -> HIGH_INTENT
- If user is just asking questions about what something does or costs -> INQUIRY
- Simple greetings without any product interest -> GREETING

Conversation History:
{conversation_history}

Current User Message: {message}

Respond with ONLY one word: GREETING, INQUIRY, or HIGH_INTENT"""
        )
    
    def classify(self, message: str, conversation_history: str = "") -> Tuple[Intent, float]:
        """
        Classify a user message into an intent category.
        
        Args:
            message: The user's message to classify
            conversation_history: Previous conversation for context
            
        Returns:
            Tuple of (Intent enum, confidence score)
        """
        # Format the prompt
        prompt = self.classification_prompt.format(
            message=message,
            conversation_history=conversation_history if conversation_history else "No previous conversation"
        )
        
        # Get LLM response
        response = self.llm.invoke(prompt)
        result = response.content.strip().upper()
        
        # Map response to Intent enum
        intent_map = {
            "GREETING": Intent.GREETING,
            "INQUIRY": Intent.INQUIRY,
            "HIGH_INTENT": Intent.HIGH_INTENT
        }
        
        detected_intent = intent_map.get(result, Intent.UNKNOWN)
        
        # Confidence is 1.0 if we got a valid response, 0.5 otherwise
        confidence = 1.0 if detected_intent != Intent.UNKNOWN else 0.5
        
        return detected_intent, confidence
    
    def get_intent_description(self, intent: Intent) -> str:
        """
        Get a human-readable description of an intent.
        
        Args:
            intent: The Intent enum value
            
        Returns:
            String description of the intent
        """
        descriptions = {
            Intent.GREETING: "User is making casual conversation or greeting",
            Intent.INQUIRY: "User is asking about products, pricing, or features",
            Intent.HIGH_INTENT: "User shows interest in signing up or purchasing",
            Intent.UNKNOWN: "Could not determine user intent"
        }
        return descriptions.get(intent, "Unknown intent")


# Rule-based fallback for faster classification (used when LLM is slow)
def quick_intent_check(message: str) -> Intent:
    """
    Quick rule-based intent check as fallback.
    
    This is faster than LLM but less accurate.
    Used for obvious cases or when LLM is unavailable.
    
    Args:
        message: User message to classify
        
    Returns:
        Intent enum
    """
    message_lower = message.lower().strip()
    
    # High intent keywords
    high_intent_keywords = [
        "sign up", "signup", "subscribe", "purchase", "buy",
        "get started", "start trial", "try the", "want the",
        "i want to try", "i want to sign", "i'll take",
        "interested in signing", "ready to", "let's do it",
        "i'm in", "count me in", "let me sign up"
    ]
    
    # Greeting keywords
    greeting_keywords = [
        "hi", "hello", "hey", "good morning", "good afternoon",
        "good evening", "howdy", "what's up", "sup", "greetings"
    ]
    
    # Check for high intent first (higher priority)
    for keyword in high_intent_keywords:
        if keyword in message_lower:
            return Intent.HIGH_INTENT
    
    # Check for pure greetings (very short messages)
    for keyword in greeting_keywords:
        if message_lower.startswith(keyword) and len(message_lower.split()) <= 5:
            return Intent.GREETING
    
    # Default to inquiry
    return Intent.INQUIRY
