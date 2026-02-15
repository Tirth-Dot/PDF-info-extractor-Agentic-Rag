"""
Configuration module for RAG Enterprise System
Centralized configuration management with environment variables
"""

import os
from pathlib import Path
from typing import Optional

class Config:
    """Application configuration"""
    
    # Database Configuration
    CHROMA_PATH: str = os.getenv("CHROMA_PATH", "chroma")
    DATA_PATH: str = os.getenv("DATA_PATH", "data")
    
    # Ollama Configuration
    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-oss:120b-cloud")
    OLLAMA_NUM_CTX: int = int(os.getenv("OLLAMA_NUM_CTX", "1024"))
    QUERY_TIMEOUT: int = int(os.getenv("QUERY_TIMEOUT", "60"))
    
    # Logging Configuration
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_DIR: str = os.getenv("LOG_DIR", "logs")
    AUDIT_LOG_PATH: str = os.getenv("AUDIT_LOG_PATH", "audit_logs")
    
    # Processing Configuration
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "2000"))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "200"))
    NUM_SEARCH_RESULTS: int = int(os.getenv("NUM_SEARCH_RESULTS", "20"))
    
    # Security Configuration
    ENABLE_AUDIT_TRAIL: bool = os.getenv("ENABLE_AUDIT_TRAIL", "true").lower() == "true"
    REQUIRE_USER_ID: bool = os.getenv("REQUIRE_USER_ID", "false").lower() == "true"
    
    # Deployment Configuration
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")  # development, staging, production
    
    @classmethod
    def validate(cls) -> bool:
        """Validate configuration"""
        required_dirs = [cls.CHROMA_PATH, cls.DATA_PATH, cls.LOG_DIR, cls.AUDIT_LOG_PATH]
        for dir_path in required_dirs:
            Path(dir_path).mkdir(exist_ok=True, parents=True)
        return True
    
    @classmethod
    def get_config_summary(cls) -> dict:
        """Get configuration summary"""
        return {
            "chroma_path": cls.CHROMA_PATH,
            "data_path": cls.DATA_PATH,
            "ollama_host": cls.OLLAMA_HOST,
            "embedding_model": cls.EMBEDDING_MODEL,
            "llm_model": cls.LLM_MODEL,
            "environment": cls.ENVIRONMENT,
            "audit_enabled": cls.ENABLE_AUDIT_TRAIL,
        }


# Initialize configuration
Config.validate()
