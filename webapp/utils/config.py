import os
from dotenv import load_dotenv

load_dotenv(override=True)

class Config:
    NEO4J_URI = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
    NEO4J_USER = "neo4j"
    NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

    VECTOR_INDEX_NAME = "feedback_vector_index"
    EMBEDDING_MODEL = "text-embedding-3-small"
    LLM_MODEL = "gpt-4o"
    EMBEDDING_DIMENSION = 1536

config = Config()
