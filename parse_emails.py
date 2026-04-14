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
SUBJECT_KEYWORDS = [
    "ai engineering intern",
    "intern",
    "application for ai engineering",
    "application for ai engineeting",
]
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
        "keywords": ["chatgpt", "chat gpt", "gpt-4", "gpt4", "bard"],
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


def sanitize_name(name: str) -> str:
    """Remove filesystem-unsafe characters from a name."""
    return re.sub(r'[<>:"/\\|?*]', '', name).strip()


def create_candidate_folder(base_dir: Path, name: str) -> Path:
    """Create and return the candidate's folder. No-op if it already exists."""
    folder = base_dir / sanitize_name(name)
    folder.mkdir(exist_ok=True)
    return folder


def save_email_body(folder: Path, body: str) -> None:
    """Save email body to email_body.txt. Does not overwrite if file exists."""
    target = folder / "email_body.txt"
    if not target.exists():
        target.write_text(body, encoding="utf-8")


def save_attachment(folder: Path, filename: str, data: bytes) -> None:
    """Save an attachment to the candidate folder."""
    target = folder / filename
    target.write_bytes(data)


def load_processed_uids(filepath: Path) -> set:
    """Load previously processed UIDs from JSON file. Returns empty set if file missing."""
    if not filepath.exists():
        return set()
    with open(filepath, "r") as f:
        data = json.load(f)
    return set(data.get("uids", []))


def save_processed_uids(filepath: Path, uids: set) -> None:
    """Persist the full set of processed UIDs to JSON file."""
    with open(filepath, "w") as f:
        json.dump({"uids": sorted(uids)}, f, indent=2)


def load_all_candidates(base_dir: Path) -> list:
    """
    Load all candidates from their folders.
    Each candidate folder must have email_body.txt.
    Returns list of dicts: {name, body, score, signals}
    """
    candidates = []
    for folder in sorted(base_dir.iterdir()):
        if not folder.is_dir():
            continue
        body_file = folder / "email_body.txt"
        if not body_file.exists():
            continue
        body = body_file.read_text(encoding="utf-8")
        result = score_candidate(body)
        candidates.append({
            "name": folder.name,
            "body": body,
            "score": result["total"],
            "signals": result["signals"],
        })
    return sorted(candidates, key=lambda c: c["score"], reverse=True)


def generate_priority_md(candidates: list, output_path: Path) -> None:
    """Write ranked candidate list to priority.md."""
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# Candidate Priority — AI Engineering Intern",
        f"Last updated: {now}",
        "",
    ]
    for rank, candidate in enumerate(candidates, start=1):
        signals_str = ", ".join(candidate["signals"]) if candidate["signals"] else "None detected"
        lines += [
            "---",
            "",
            f"## Rank {rank} — {candidate['name']} (Score: {candidate['score']}/100)",
            f"**Matched signals:** {signals_str}",
            "",
            "**Email:**",
            "",
            candidate["body"].strip(),
            "",
        ]
    output_path.write_text("\n".join(lines), encoding="utf-8")


def extract_parts(raw_message: bytes) -> tuple:
    """
    Parse a raw email message.
    Returns (body_text, [(filename, data), ...]) for attachments.
    """
    msg = email.message_from_bytes(raw_message)
    body = ""
    attachments = []

    for part in msg.walk():
        content_disposition = part.get("Content-Disposition", "")
        content_type = part.get_content_type()

        if part.get_filename():
            # It's an attachment
            filename = part.get_filename()
            data = part.get_payload(decode=True)
            if data:
                attachments.append((filename, data))
        elif content_type == "text/plain" and "attachment" not in content_disposition:
            payload = part.get_payload(decode=True)
            if payload:
                charset = part.get_content_charset() or "utf-8"
                body += payload.decode(charset, errors="replace")

    return body.strip(), attachments


def subject_matches_filter(subject: str) -> bool:
    """Return True when subject contains any accepted keyword/phrase."""
    normalized = (subject or "").strip().lower()
    return any(keyword in normalized for keyword in SUBJECT_KEYWORDS)


def fetch_new_emails(gmail_user: str, app_password: str, processed_uids: set) -> list:
    """
    Connect to Gmail IMAP, fetch emails and keep only those matching subject keywords
    that haven't been processed yet.
    Returns list of dicts: {uid, sender_name, sender_email, body, attachments}
    """
    results = []

    print(f"Connecting to {GMAIL_IMAP} as {gmail_user}...")
    with imapclient.IMAPClient(GMAIL_IMAP, ssl=True) as client:
        client.login(gmail_user, app_password)
        print("Login successful.")
        client.select_folder("INBOX", readonly=True)
        print("INBOX selected.")

        uids = client.search(["ALL"])
        print(f"Total emails in INBOX: {len(uids)}")

        new_uids = [uid for uid in uids if uid not in processed_uids]
        print(f"New (unprocessed) emails: {len(new_uids)}")
        if not new_uids:
            return results

        # Fetch only headers first to filter by subject before downloading bodies
        print("Fetching email envelopes (headers)...")
        envelopes = client.fetch(new_uids, ["ENVELOPE"])
        matching_uids = []
        uid_subjects = {}
        for uid, data in envelopes.items():
            envelope = data[b"ENVELOPE"]
            subject_raw = envelope.subject
            if isinstance(subject_raw, bytes):
                subject = subject_raw.decode(errors="replace")
            elif subject_raw is None:
                subject = ""
            else:
                subject = str(subject_raw)
            if subject_matches_filter(subject):
                matching_uids.append(uid)
                uid_subjects[uid] = (subject, envelope)

        print(f"Emails matching subject filter: {len(matching_uids)}")
        if not matching_uids:
            return results

        # Now fetch full bodies only for matching emails
        print(f"Fetching full bodies for {len(matching_uids)} matching email(s)...")
        messages = client.fetch(matching_uids, ["RFC822"])

        for uid, data in messages.items():
            raw = data[b"RFC822"]
            envelope = uid_subjects[uid][1]

            # Extract sender name and email
            if envelope.from_:
                sender = envelope.from_[0]
                sender_email = f"{sender.mailbox.decode()}@{sender.host.decode()}"
                if sender.name:
                    sender_name = sender.name.decode(errors="replace").strip('"')
                else:
                    sender_name = sender_email
            else:
                sender_name = f"Unknown-{uid}"
                sender_email = ""

            body, attachments = extract_parts(raw)

            results.append({
                "uid": uid,
                "sender_name": sender_name,
                "sender_email": sender_email,
                "body": body,
                "attachments": attachments,
            })

    return results


def main():
    gmail_user = os.getenv("GMAIL_USER")
    app_password = os.getenv("GMAIL_APP_PASSWORD")

    if not gmail_user or not app_password:
        print("ERROR: GMAIL_USER and GMAIL_APP_PASSWORD must be set in .env")
        raise SystemExit(1)

    processed_uids = load_processed_uids(PROCESSED_FILE)
    print(f"Already processed: {len(processed_uids)} emails")

    print("Connecting to Gmail...")
    try:
        new_emails = fetch_new_emails(gmail_user, app_password, processed_uids)
    except Exception as e:
        print(f"ERROR: Failed to connect to Gmail IMAP: {e}")
        raise SystemExit(1)

    print(f"Found {len(new_emails)} new email(s) to process")

    for item in new_emails:
        name = item["sender_name"]
        print(f"  Processing: {name}")

        folder = create_candidate_folder(BASE_DIR, name)
        save_email_body(folder, item["body"])

        for filename, data in item["attachments"]:
            print(f"    Saving attachment: {filename}")
            try:
                save_attachment(folder, filename, data)
            except Exception as e:
                print(f"    WARNING: Could not save {filename}: {e}")

        processed_uids.add(item["uid"])

    save_processed_uids(PROCESSED_FILE, processed_uids)

    print("Generating priority.md...")
    candidates = load_all_candidates(BASE_DIR)
    generate_priority_md(candidates, PRIORITY_FILE)
    print(f"Done. {len(candidates)} candidate(s) ranked in priority.md")


if __name__ == "__main__":
    main()
