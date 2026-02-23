"""
Configuration for the LinkedIn Content Agent.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# --- Model Settings ---
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL = "claude-sonnet-4-5-20250929"
MAX_TOKENS_EXTRACTION = 4096
MAX_TOKENS_DRAFTING = 2048
MAX_TOKENS_REFINEMENT = 2048

# --- LinkedIn Post Defaults ---
DEFAULT_POST_MAX_LENGTH = 3000
IDEAL_POST_LENGTH = "800-1500 characters"

# --- Knowledge Base Settings ---
KB_DIR = os.path.join(os.path.dirname(__file__), "knowledge_base")
KB_RETRIEVAL_TOP_K = 10  # Number of relevant chunks to pull for each new document
KB_CHUNK_SIZE = 1500     # Characters per chunk when indexing
KB_CHUNK_OVERLAP = 200   # Overlap between chunks
