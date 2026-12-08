import os

# The Groq client is created at import time; tests never call it.
os.environ.setdefault("GROQ_API_KEY", "test-key")
