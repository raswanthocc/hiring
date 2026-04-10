import sys
sys.path.insert(0, str(__file__).rsplit("/tests", 1)[0])

from parse_emails import score_candidate

def test_score_empty_body():
    result = score_candidate("")
    assert result["total"] == 0
    assert isinstance(result["signals"], list)

def test_score_python():
    result = score_candidate("I have strong Python and JavaScript skills.")
    assert result["total"] >= 15

def test_score_claude_codex():
    result = score_candidate("I use Claude and Codex daily in my workflow.")
    assert result["total"] >= 15

def test_score_chatgpt_less_than_claude():
    claude_score = score_candidate("I use Claude for all my AI work.")["total"]
    chatgpt_score = score_candidate("I use ChatGPT for all my AI work.")["total"]
    assert claude_score > chatgpt_score

def test_score_domain_relevance():
    result = score_candidate("I built a RAG pipeline for document parsing and voice orchestration.")
    assert result["total"] >= 30

def test_score_max_100():
    body = """
    I use Claude, Codex, Python, JavaScript, React, LangChain, OpenAI API, Gemini API,
    RAG pipelines, document parsing, audio analysis, video analysis, voice chat orchestration,
    LLMs, embeddings, deployed projects on GitHub, built and shipped multiple AI products.
    """
    result = score_candidate(body)
    assert result["total"] <= 100

def test_signals_listed():
    result = score_candidate("I use Claude and Python for my RAG pipeline.")
    assert len(result["signals"]) > 0

def test_github_copilot_scores_once():
    result = score_candidate("I use GitHub Copilot in my workflow.")
    # Should match Claude/Codex usage (15pts) + Quality of AI usage note (5pts via "workflow")
    # Should NOT double-count into ChatGPT category
    assert "Claude/Codex usage" in result["signals"]
    assert "ChatGPT/general AI tool usage" not in result["signals"]


def test_generate_priority_md():
    import tempfile
    from pathlib import Path
    from parse_emails import generate_priority_md

    candidates = [
        {"name": "Alice", "score": 80, "signals": ["Python/JavaScript fundamentals"], "body": "I love Python."},
        {"name": "Bob", "score": 40, "signals": ["ChatGPT/general AI tool usage"], "body": "I use ChatGPT."},
    ]
    with tempfile.TemporaryDirectory() as tmpdir:
        output = Path(tmpdir) / "priority.md"
        generate_priority_md(candidates, output)
        content = output.read_text()
        assert "Rank 1 — Alice" in content
        assert "Rank 2 — Bob" in content
        assert "80/100" in content
