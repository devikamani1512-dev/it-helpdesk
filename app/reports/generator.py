from pathlib import Path
from app.db.database import Session, Incident
from app.llm import llm

REPORT_DIR = Path("data/reports")

def generate_report(incident_id: int) -> Path:
    with Session() as s:
        inc = s.get(Incident, int(incident_id))
        if inc is None:
            raise ValueError("Incident not found")

        summary = llm.invoke(
            "Write a 3-line professional incident summary and one follow-up recommendation. "
            "Use ONLY the facts below. Do NOT claim any action that is not listed under 'Actions taken'.\n"
            f"Issue: {inc.issue}\nCategory: {inc.category}\nSeverity: {inc.severity}\n"
            f"Status: {inc.status}\nActions taken: {inc.answer}").text

        md = f"""# Incident Report #{inc.id}

| Field | Value |
|---|---|
| Category | {inc.category} |
| Severity | {inc.severity} |
| Status | {inc.status} |
| Ticket | {inc.ticket_id or "N/A"} |
| Reported at | {inc.created_at:%Y-%m-%d %H:%M} UTC |

## Issue
{inc.issue}

## Actions Taken
{inc.answer}

## Summary & Recommendation
{summary}
"""
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        path = REPORT_DIR / f"incident_{inc.id}.md"      # ID number mattum, user input illa
        path.write_text(md, encoding="utf-8")
        return path

if __name__ == "__main__":
    print(generate_report(1))