"""
AutoStream Conversational AI Agent using LangGraph

This module implements the main agent using LangGraph for state management.
The agent handles:
1. Intent detection
2. RAG-based knowledge retrieval
3. Lead capture workflow
"""

import os
import re
from typing import TypedDict, Annotated, List, Optional
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from .intent_classifier import IntentClassifier, Intent
from .rag_pipeline import get_rag_pipeline
from .tools import mock_lead_capture, LeadCaptureState


# State definition for LangGraph
class AgentState(TypedDict):
    """
    State schema for the AutoStream agent.
    
    Attributes:
        messages: List of conversation messages
        current_intent: The detected intent of the latest user message
        lead_state: Current state of lead capture process
        context: Retrieved RAG context for the current query
        should_end: Flag to indicate conversation end
    """
    messages: List[dict]
    current_intent: str
    lead_state: dict
    context: str
    should_end: bool


class AutoStreamAgent:
    """
    Main conversational AI agent for AutoStream.
    
    Uses LangGraph for state management and workflow orchestration.
    Integrates RAG for knowledge retrieval and handles lead capture.
    """
    
    def __init__(self, knowledge_base_path: str = "knowledge_base"):
        """
        Initialize the AutoStream agent.
        
        Args:
            knowledge_base_path: Path to the knowledge base directory
        """
        # Initialize components
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            temperature=0.7
        )
        self.intent_classifier = IntentClassifier()
        self.rag_pipeline = get_rag_pipeline(knowledge_base_path)
        self.lead_capture = LeadCaptureState()
        
        # Initialize RAG
        print("[Agent] Initializing RAG pipeline...")
        self.rag_pipeline.initialize_vector_store()
        
        # Build the graph
        self.graph = self._build_graph()
        
        # Create checkpointer for memory persistence
        self.memory = MemorySaver()
        self.app = self.graph.compile(checkpointer=self.memory)
        
        # System prompt for the agent
        self.system_prompt = """You are a helpful sales assistant for AutoStream, an AI-powered video editing SaaS platform for content creators.

Your personality:
- Friendly and professional
- Knowledgeable about video editing and content creation
- Helpful without being pushy

Your capabilities:
1. Answer questions about AutoStream's pricing, features, and policies
2. Help users understand which plan suits their needs
3. Collect lead information from interested users

IMPORTANT RULES:
- Use the provided context to answer product-related questions
- If you don't have information in the context, say you'll check and get back
- When a user shows interest in signing up, ask for their details one at a time
- Be conversational and natural, don't sound like a robot
- Never make up pricing or features not in the context

Current Lead Capture State: {lead_state}
Retrieved Context: {context}"""
    
    def _build_graph(self) -> StateGraph:
        """
        Build the LangGraph workflow.
        
        Returns:
            Compiled StateGraph
        """
        # Create the graph
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("classify_intent", self._classify_intent)
        workflow.add_node("retrieve_context", self._retrieve_context)
        workflow.add_node("generate_response", self._generate_response)
        workflow.add_node("capture_lead", self._capture_lead)
        
        # Set entry point
        workflow.set_entry_point("classify_intent")
        
        # Add edges
        workflow.add_conditional_edges(
            "classify_intent",
            self._route_by_intent,
            {
                "retrieve": "retrieve_context",
                "capture": "capture_lead",
                "respond": "generate_response"
            }
        )
        
        workflow.add_edge("retrieve_context", "generate_response")
        workflow.add_edge("capture_lead", "generate_response")
        workflow.add_edge("generate_response", END)
        
        return workflow
    
    def _classify_intent(self, state: AgentState) -> AgentState:
        """
        Classify the intent of the latest user message.
        
        Args:
            state: Current agent state
            
        Returns:
            Updated state with classified intent
        """
        # Get the latest user message
        messages = state.get("messages", [])
        if not messages:
            state["current_intent"] = Intent.UNKNOWN.value
            return state
        
        latest_message = messages[-1]["content"]
        
        # Get conversation history for context
        history = "\n".join([
            f"{'User' if m['role'] == 'user' else 'Agent'}: {m['content']}"
            for m in messages[:-1][-6:]  # Last 6 messages for context
        ])
        
        # Classify intent
        intent, confidence = self.intent_classifier.classify(latest_message, history)
        state["current_intent"] = intent.value
        
        print(f"[Agent] Detected intent: {intent.value} (confidence: {confidence})")
        
        return state
    
    def _route_by_intent(self, state: AgentState) -> str:
        """
        Route to the appropriate node based on intent.
        
        Args:
            state: Current agent state
            
        Returns:
            Next node name
        """
        intent = state.get("current_intent", "unknown")
        lead_state = state.get("lead_state", {})
        
        # If we're in lead capture mode, continue capturing
        if lead_state.get("is_capturing") and not lead_state.get("is_complete"):
            return "capture"
        
        # Route based on intent
        if intent == Intent.HIGH_INTENT.value:
            return "capture"
        elif intent == Intent.INQUIRY.value:
            return "retrieve"
        else:  # GREETING or UNKNOWN
            return "respond"
    
    def _retrieve_context(self, state: AgentState) -> AgentState:
        """
        Retrieve relevant context from RAG pipeline.
        
        Args:
            state: Current agent state
            
        Returns:
            Updated state with retrieved context
        """
        messages = state.get("messages", [])
        if messages:
            query = messages[-1]["content"]
            context = self.rag_pipeline.get_context(query)
            state["context"] = context
            print(f"[Agent] Retrieved context ({len(context)} chars)")
        else:
            state["context"] = ""
        
        return state
    
    def _extract_lead_info(self, message: str, lead_state: dict) -> dict:
        """
        Extract lead information from user message.
        
        Args:
            message: User message
            lead_state: Current lead state
            
        Returns:
            Updated lead state
        """
        message_lower = message.lower()
        
        # Extract email using regex
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        email_match = re.search(email_pattern, message)
        if email_match:
            lead_state["email"] = email_match.group()
        
        # Extract platform
        platforms = ["youtube", "instagram", "tiktok", "twitch", "facebook", "twitter", "linkedin"]
        for platform in platforms:
            if platform in message_lower:
                lead_state["platform"] = platform.capitalize()
                break
        
        # Extract name (if it looks like a name response)
        if not lead_state.get("name"):
            # Check if message is a simple name (1-3 words, no special chars)
            words = message.strip().split()
            if 1 <= len(words) <= 3 and all(word.isalpha() for word in words):
                # Check it's not a platform or common word
                if message_lower not in platforms and message_lower not in ["hi", "hello", "yes", "no", "okay", "thanks"]:
                    lead_state["name"] = message.strip().title()
        
        return lead_state
    
    def _capture_lead(self, state: AgentState) -> AgentState:
        """
        Handle lead capture workflow.
        
        Args:
            state: Current agent state
            
        Returns:
            Updated state with lead information
        """
        lead_state = state.get("lead_state", {
            "name": None,
            "email": None,
            "platform": None,
            "is_capturing": True,
            "is_complete": False,
            "missing_fields": ["name", "email", "platform"]
        })
        
        # Mark that we're in capture mode
        lead_state["is_capturing"] = True
        
        # Try to extract info from latest message
        messages = state.get("messages", [])
        if messages:
            latest = messages[-1]["content"]
            lead_state = self._extract_lead_info(latest, lead_state)
        
        # Update missing fields
        missing = []
        if not lead_state.get("name"):
            missing.append("name")
        if not lead_state.get("email"):
            missing.append("email")
        if not lead_state.get("platform"):
            missing.append("platform")
        
        lead_state["missing_fields"] = missing
        lead_state["is_complete"] = len(missing) == 0
        
        # If complete, execute the tool
        if lead_state["is_complete"]:
            result = mock_lead_capture(
                lead_state["name"],
                lead_state["email"],
                lead_state["platform"]
            )
            lead_state["capture_result"] = result
            lead_state["is_capturing"] = False
        
        state["lead_state"] = lead_state
        
        return state
    
    def _generate_response(self, state: AgentState) -> AgentState:
        """
        Generate agent response based on current state.
        
        Args:
            state: Current agent state
            
        Returns:
            Updated state with agent response
        """
        messages = state.get("messages", [])
        intent = state.get("current_intent", "unknown")
        context = state.get("context", "No specific context available.")
        lead_state = state.get("lead_state", {})
        
        # Build conversation messages for LLM
        llm_messages = [
            SystemMessage(content=self.system_prompt.format(
                lead_state=lead_state,
                context=context
            ))
        ]
        
        # Add conversation history (last 10 messages for memory)
        for msg in messages[-10:]:
            if msg["role"] == "user":
                llm_messages.append(HumanMessage(content=msg["content"]))
            else:
                llm_messages.append(AIMessage(content=msg["content"]))
        
        # Add specific instructions based on state
        if lead_state.get("is_complete") and lead_state.get("capture_result"):
            # Lead was just captured
            llm_messages.append(SystemMessage(
                content=f"The lead has been successfully captured! Thank the user warmly and confirm their details: Name: {lead_state.get('name')}, Email: {lead_state.get('email')}, Platform: {lead_state.get('platform')}. Let them know someone from the team will reach out soon."
            ))
        elif lead_state.get("is_capturing") and lead_state.get("missing_fields"):
            # We need more info
            missing = lead_state.get("missing_fields", [])
            llm_messages.append(SystemMessage(
                content=f"We still need the following information from the user: {', '.join(missing)}. Ask for the NEXT missing item in a friendly, conversational way. Only ask for ONE item at a time."
            ))
        
        # Generate response
        response = self.llm.invoke(llm_messages)
        
        # Add response to messages
        messages.append({
            "role": "assistant",
            "content": response.content
        })
        
        state["messages"] = messages
        
        return state
    
    def chat(self, user_message: str, thread_id: str = "default") -> str:
        """
        Process a user message and return agent response.
        
        Args:
            user_message: The user's input message
            thread_id: Conversation thread identifier for memory
            
        Returns:
            Agent's response string
        """
        # Get current state from memory or create new
        config = {"configurable": {"thread_id": thread_id}}
        
        try:
            current_state = self.app.get_state(config)
            messages = current_state.values.get("messages", []) if current_state.values else []
            lead_state = current_state.values.get("lead_state", {}) if current_state.values else {}
        except:
            messages = []
            lead_state = {}
        
        # Add user message
        messages.append({
            "role": "user",
            "content": user_message
        })
        
        # Create input state
        input_state = {
            "messages": messages,
            "current_intent": "",
            "lead_state": lead_state,
            "context": "",
            "should_end": False
        }
        
        # Run the graph
        result = self.app.invoke(input_state, config)
        
        # Get the last assistant message
        response_messages = result.get("messages", [])
        if response_messages:
            for msg in reversed(response_messages):
                if msg.get("role") == "assistant":
                    return msg["content"]
        
        return "I apologize, I'm having trouble processing your request. Could you please try again?"
    
    def reset_conversation(self, thread_id: str = "default") -> None:
        """
        Reset the conversation state for a thread.
        
        Args:
            thread_id: Conversation thread identifier
        """
        # Clear the memory for this thread
        self.lead_capture.reset()
        print(f"[Agent] Conversation reset for thread: {thread_id}")
