# parse_emails.py
import os
import re
import json
import email
import datetime
from pathlib import Path
from dotenv import load_dotenv
import imapclient

load_dotenv()

BASE_DIR = Path(__file__).parent
PROCESSED_FILE = BASE_DIR / "processed.json"
PRIORITY_FILE = BASE_DIR / "priority.md"
SUBJECT_FILTER = "AI Engineering Intern"
GMAIL_IMAP = "imap.gmail.com"

SCORING_RUBRIC = [
    {
        "name": "Python/JavaScript fundamentals",
        "weight": 15,
        "keywords": ["python", "javascript", "js", "typescript"],
    },
    {
        "name": "React/APIs/backend",
        "weight": 10,
        "keywords": ["react", "api", "backend", "rest", "graphql", "node", "express", "fastapi", "flask", "django"],
    },
    {
        "name": "AI/ML knowledge",
        "weight": 15,
        "keywords": ["llm", "llms", "embedding", "embeddings", "rag", "machine learning", "ml", "fine-tun", "transformer", "neural"],
    },
    {
        "name": "Domain relevance",
        "weight": 15,
        "keywords": ["document parsing", "document processing", "audio analysis", "video analysis", "voice orchestration", "chat orchestration", "large document", "speech", "transcription", "ocr"],
    },
    {
        "name": "LangChain/OpenAI/Gemini exposure",
        "weight": 10,
        "keywords": ["langchain", "openai", "gemini", "anthropic", "hugging face", "huggingface", "llamaindex", "llama index"],
    },
    {
        "name": "Claude/Codex usage",
        "weight": 15,
        "keywords": ["claude", "codex", "github copilot", "cursor"],
    },
    {
        "name": "ChatGPT/general AI tool usage",
        "weight": 5,
        "keywords": ["chatgpt", "chat gpt", "gpt-4", "gpt4", "bard", "copilot"],
    },
    {
        "name": "Projects built and shipped",
        "weight": 10,
        "keywords": ["github.com", "deployed", "shipped", "built and", "open source", "portfolio", "project link", "live at", "demo"],
    },
    {
        "name": "Quality of AI usage note",
        "weight": 5,
        "keywords": ["workflow", "productivity", "accelerate", "speed up", "automate", "integrate", "used ai to", "ai-powered", "ai powered"],
    },
]


def score_candidate(body: str) -> dict:
    """Score a candidate's email body. Returns {"total": int, "signals": [str]}."""
    text = body.lower()
    total = 0
    signals = []

    for criterion in SCORING_RUBRIC:
        for keyword in criterion["keywords"]:
            if keyword in text:
                total += criterion["weight"]
                signals.append(criterion["name"])
                break  # only score each criterion once

    total = min(total, 100)
    return {"total": total, "signals": signals}
