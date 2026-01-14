"""
RAG Pipeline Module for AutoStream Agent

This module handles the Retrieval-Augmented Generation (RAG) functionality.
It loads knowledge base documents, creates embeddings, and retrieves relevant
information based on user queries.
"""

import os
import json
from typing import List, Optional
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_core.documents import Document


class RAGPipeline:
    """
    RAG Pipeline for retrieving relevant information from the knowledge base.
    
    This class handles:
    1. Loading documents from JSON and Markdown files
    2. Splitting documents into chunks
    3. Creating embeddings using Google's embedding model
    4. Storing and retrieving from FAISS vector store
    """
    
    def __init__(self, knowledge_base_path: str = "knowledge_base"):
        """
        Initialize the RAG pipeline.
        
        Args:
            knowledge_base_path: Path to the directory containing knowledge base files
        """
        self.knowledge_base_path = knowledge_base_path
        self.vector_store: Optional[FAISS] = None
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model="models/embedding-001"
        )
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        
    def load_json_documents(self, file_path: str) -> List[Document]:
        """
        Load and parse JSON knowledge base file.
        
        Args:
            file_path: Path to the JSON file
            
        Returns:
            List of Document objects created from JSON content
        """
        documents = []
        
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Process company info
        if 'company_info' in data:
            company = data['company_info']
            content = f"Company: {company.get('name', '')}\n"
            content += f"Tagline: {company.get('tagline', '')}\n"
            content += f"Description: {company.get('description', '')}"
            documents.append(Document(
                page_content=content,
                metadata={"source": "company_info", "type": "json"}
            ))
        
        # Process pricing plans
        if 'pricing_plans' in data:
            for plan in data['pricing_plans']:
                content = f"Plan: {plan.get('name', '')}\n"
                content += f"Price: {plan.get('price', '')}\n"
                content += f"Features: {', '.join(plan.get('features', []))}\n"
                content += f"Best for: {plan.get('best_for', '')}"
                documents.append(Document(
                    page_content=content,
                    metadata={"source": "pricing", "plan": plan.get('name', ''), "type": "json"}
                ))
        
        # Process policies
        if 'company_policies' in data:
            policies = data['company_policies']
            content = "Company Policies:\n"
            content += f"Refund Policy: {policies.get('refund_policy', '')}\n"
            content += f"Free Trial: {policies.get('free_trial', '')}\n"
            content += f"Cancellation: {policies.get('cancellation', '')}\n"
            if 'support' in policies:
                content += f"Basic Plan Support: {policies['support'].get('basic_plan', '')}\n"
                content += f"Pro Plan Support: {policies['support'].get('pro_plan', '')}"
            documents.append(Document(
                page_content=content,
                metadata={"source": "policies", "type": "json"}
            ))
        
        # Process FAQ
        if 'faq' in data:
            for faq in data['faq']:
                content = f"Q: {faq.get('question', '')}\nA: {faq.get('answer', '')}"
                documents.append(Document(
                    page_content=content,
                    metadata={"source": "faq", "type": "json"}
                ))
        
        return documents
    
    def load_markdown_documents(self, file_path: str) -> List[Document]:
        """
        Load and parse Markdown knowledge base file.
        
        Args:
            file_path: Path to the Markdown file
            
        Returns:
            List of Document objects created from Markdown content
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Create a single document from markdown
        doc = Document(
            page_content=content,
            metadata={"source": file_path, "type": "markdown"}
        )
        
        # Split the document into smaller chunks
        chunks = self.text_splitter.split_documents([doc])
        return chunks
    
    def initialize_vector_store(self) -> None:
        """
        Load all documents from knowledge base and create vector store.
        
        This method:
        1. Scans the knowledge base directory for JSON and MD files
        2. Loads and parses each file
        3. Creates embeddings and stores them in FAISS
        """
        all_documents = []
        
        # Get the absolute path
        if not os.path.isabs(self.knowledge_base_path):
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            kb_path = os.path.join(base_dir, self.knowledge_base_path)
        else:
            kb_path = self.knowledge_base_path
        
        # Load all files from knowledge base directory
        if os.path.exists(kb_path):
            for filename in os.listdir(kb_path):
                file_path = os.path.join(kb_path, filename)
                
                if filename.endswith('.json'):
                    docs = self.load_json_documents(file_path)
                    all_documents.extend(docs)
                    print(f"[RAG] Loaded {len(docs)} documents from {filename}")
                    
                elif filename.endswith('.md'):
                    docs = self.load_markdown_documents(file_path)
                    all_documents.extend(docs)
                    print(f"[RAG] Loaded {len(docs)} chunks from {filename}")
        
        if not all_documents:
            raise ValueError(f"No documents found in knowledge base at {kb_path}")
        
        # Create FAISS vector store
        print(f"[RAG] Creating vector store with {len(all_documents)} documents...")
        self.vector_store = FAISS.from_documents(all_documents, self.embeddings)
        print("[RAG] Vector store initialized successfully!")
    
    def retrieve(self, query: str, k: int = 3) -> List[Document]:
        """
        Retrieve relevant documents for a query.
        
        Args:
            query: The user's query
            k: Number of documents to retrieve
            
        Returns:
            List of relevant Document objects
        """
        if self.vector_store is None:
            self.initialize_vector_store()
        
        # Perform similarity search
        docs = self.vector_store.similarity_search(query, k=k)
        return docs
    
    def get_context(self, query: str, k: int = 3) -> str:
        """
        Get formatted context string for a query.
        
        Args:
            query: The user's query
            k: Number of documents to retrieve
            
        Returns:
            Formatted string containing relevant context
        """
        docs = self.retrieve(query, k)
        
        context_parts = []
        for i, doc in enumerate(docs, 1):
            context_parts.append(f"[Source {i}]\n{doc.page_content}")
        
        return "\n\n".join(context_parts)


# Singleton instance for use across the application
_rag_pipeline: Optional[RAGPipeline] = None

def get_rag_pipeline(knowledge_base_path: str = "knowledge_base") -> RAGPipeline:
    """
    Get or create the RAG pipeline singleton.
    
    Args:
        knowledge_base_path: Path to knowledge base directory
        
    Returns:
        RAGPipeline instance
    """
    global _rag_pipeline
    if _rag_pipeline is None:
        _rag_pipeline = RAGPipeline(knowledge_base_path)
    return _rag_pipeline
