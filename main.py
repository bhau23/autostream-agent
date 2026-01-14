#!/usr/bin/env python3
"""
AutoStream Agent - Main Entry Point

This script provides a command-line interface to interact with
the AutoStream conversational AI agent.

Usage:
    python main.py
"""

import os
import sys

# Add the project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from dotenv import load_dotenv
from src.agent import AutoStreamAgent


def print_banner():
    """Print the welcome banner."""
    banner = """
    ╔═══════════════════════════════════════════════════════════════╗
    ║                                                               ║
    ║     █████╗ ██╗   ██╗████████╗ ██████╗ ███████╗████████╗      ║
    ║    ██╔══██╗██║   ██║╚══██╔══╝██╔═══██╗██╔════╝╚══██╔══╝      ║
    ║    ███████║██║   ██║   ██║   ██║   ██║███████╗   ██║         ║
    ║    ██╔══██║██║   ██║   ██║   ██║   ██║╚════██║   ██║         ║
    ║    ██║  ██║╚██████╔╝   ██║   ╚██████╔╝███████║   ██║         ║
    ║    ╚═╝  ╚═╝ ╚═════╝    ╚═╝    ╚═════╝ ╚══════╝   ╚═╝         ║
    ║                                                               ║
    ║        🎬 AI-Powered Video Editing Assistant 🎬               ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
    
    Welcome! I'm your AutoStream assistant. I can help you with:
    • Product information and pricing
    • Feature explanations
    • Getting started with a plan
    
    Type 'quit' or 'exit' to end the conversation.
    Type 'reset' to start a new conversation.
    ─────────────────────────────────────────────────────────────────
    """
    print(banner)


def main():
    """Main function to run the chatbot."""
    # Load environment variables
    load_dotenv()
    
    # Check for API key
    if not os.getenv("GOOGLE_API_KEY"):
        print("\n❌ Error: GOOGLE_API_KEY is not set!")
        print("Please create a .env file with your Google API key:")
        print("  GOOGLE_API_KEY=your_api_key_here")
        print("\nYou can get an API key from: https://makersuite.google.com/app/apikey")
        sys.exit(1)
    
    # Print welcome banner
    print_banner()
    
    # Initialize the agent
    print("🔄 Initializing AutoStream Agent...")
    try:
        knowledge_base_path = os.path.join(project_root, "knowledge_base")
        agent = AutoStreamAgent(knowledge_base_path)
        print("✅ Agent initialized successfully!\n")
    except Exception as e:
        print(f"❌ Failed to initialize agent: {e}")
        sys.exit(1)
    
    # Conversation loop
    thread_id = "cli_session"
    
    while True:
        try:
            # Get user input
            user_input = input("You: ").strip()
            
            # Handle special commands
            if not user_input:
                continue
            
            if user_input.lower() in ["quit", "exit", "bye", "goodbye"]:
                print("\n👋 Thank you for chatting with AutoStream! Have a great day!\n")
                break
            
            if user_input.lower() == "reset":
                agent.reset_conversation(thread_id)
                print("\n🔄 Conversation reset. Starting fresh!\n")
                continue
            
            # Get agent response
            response = agent.chat(user_input, thread_id)
            print(f"\nAutoStream: {response}\n")
            
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye! Thanks for using AutoStream!\n")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}\n")
            continue


if __name__ == "__main__":
    main()
