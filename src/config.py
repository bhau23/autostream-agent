"""
Configuration settings for AutoStream Agent

This module handles configuration loading and environment setup.
"""

import os
from dotenv import load_dotenv


def load_config():
    """
    Load configuration from environment variables.
    
    Returns:
        Dictionary containing configuration values
    """
    # Load .env file if it exists
    load_dotenv()
    
    config = {
        "google_api_key": os.getenv("GOOGLE_API_KEY"),
        "knowledge_base_path": os.getenv("KNOWLEDGE_BASE_PATH", "knowledge_base"),
        "debug_mode": os.getenv("DEBUG_MODE", "false").lower() == "true"
    }
    
    # Validate required config
    if not config["google_api_key"]:
        raise ValueError(
            "GOOGLE_API_KEY is required. Please set it in your .env file or environment variables."
        )
    
    return config


def get_knowledge_base_path():
    """
    Get the path to the knowledge base directory.
    
    Returns:
        Absolute path to knowledge base
    """
    kb_path = os.getenv("KNOWLEDGE_BASE_PATH", "knowledge_base")
    
    if not os.path.isabs(kb_path):
        # Make relative to project root
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        kb_path = os.path.join(project_root, kb_path)
    
    return kb_path
