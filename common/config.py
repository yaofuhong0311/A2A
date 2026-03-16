# common/config.py
import os
from dotenv import load_dotenv

load_dotenv()

# Agent ports
REGISTRY_PORT = 5000
CODE_READER_PORT = 5001
ANALYST_PORT = 5002
DIAGRAMMER_PORT = 5003

# Agent URLs
REGISTRY_URL = f"http://localhost:{REGISTRY_PORT}"
CODE_READER_URL = f"http://localhost:{CODE_READER_PORT}"
ANALYST_URL = f"http://localhost:{ANALYST_PORT}"
DIAGRAMMER_URL = f"http://localhost:{DIAGRAMMER_PORT}"

# LLM
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
ANTHROPIC_BASE_URL = os.getenv("ANTHROPIC_BASE_URL")
LLM_MODEL = "claude-sonnet-4-6"
