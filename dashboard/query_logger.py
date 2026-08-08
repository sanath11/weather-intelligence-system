"""
Simple query logger - appends JSON lines to a file.
No database, no complexity - just append and read.
"""
import json
from datetime import datetime
from pathlib import Path

QUERIES_FILE = Path(__file__).parent / "queries.jsonl"

def log_query(tool_name: str, location: str, result_summary: dict):
    """Append a query record to the log file."""
    record = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "tool": tool_name,
        "location": location,
        "summary": result_summary
    }
    with open(QUERIES_FILE, "a") as f:
        f.write(json.dumps(record) + "\n")

def get_recent_queries(limit: int = 50) -> list:
    """Read the last N queries from the log file."""
    if not QUERIES_FILE.exists():
        return []
    
    with open(QUERIES_FILE, "r") as f:
        lines = f.readlines()
    
    # Return last N lines, most recent first
    recent = lines[-limit:] if len(lines) > limit else lines
    return [json.loads(line) for line in reversed(recent)]
