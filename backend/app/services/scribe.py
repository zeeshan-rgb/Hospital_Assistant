import re

from .brief import numbers

SAMPLE = """Doctor: Good morning. What brings you in today?
Patient: I have had a dry cough for 5 days.
Doctor: Any fever?
Patient: No fever. It is worse at night.
Doctor: I will listen to your chest. Your temperature is 37 degrees.
Doctor: Please come back in 7 days if the cough is still there."""


def template(transcript: str) -> tuple[str, str]:
    """No model: the words are sorted by who said them, and nothing is added."""
    lines = [line.strip() for line in transcript.splitlines() if line.strip()]
    said = {who: [re.sub(rf"^{who}\s*:\s*", "", x, flags=re.I) for x in lines if x.lower().startswith(who)]
            for who in ("patient", "doctor")}
    other = [x for x in lines if not x.lower().startswith(("patient", "doctor"))]
    parts = [f"{title}:\n" + "\n".join(f"- {x}" for x in rows) for title, rows in
             [("Patient said", said["patient"]), ("Doctor said", said["doctor"]), ("Other", other)] if rows]
    return "\n\n".join(parts + ["Examination:\n\nAssessment:\n\nPlan:"]), ""


def verified(transcript: str, drafted: dict) -> tuple[str, str] | None:
    """None when the model's text is empty or holds a number that was never said."""
    notes = str(drafted.get("notes", "")).strip()
    summary = str(drafted.get("patient_summary", "")).strip()
    if not notes or numbers(f"{notes} {summary}") - numbers(transcript):
        return None
    return f"AI-written from the transcript (verify before use):\n{notes}", summary
