from __future__ import annotations

import re

DISCLAIMER = "This is not legal advice. Verify details in your handbook and check with HR."

LEGAL_PATTERNS = [r"\blegal advice\b", r"\bsue\b", r"\blawsuit\b", r"\battorney\b", r"\billegal\b"]
ACTION_PATTERNS = [r"\bwhat should i do\b", r"\bshould i report\b", r"\bpersonal advice\b"]


def prefix_for_question(question: str) -> str:
    q = question.lower()
    if any(re.search(p, q) for p in LEGAL_PATTERNS):
        return "I can summarize handbook content, but I can't provide legal advice. Please consult HR or legal counsel for case-specific guidance.\n\n"
    if any(re.search(p, q) for p in ACTION_PATTERNS):
        return "I can help summarize what the handbook says, but for action decisions you should confirm with HR.\n\n"
    return ""


def append_disclaimer(answer: str) -> str:
    if DISCLAIMER.lower() in answer.lower():
        return answer.strip()
    return f"{answer.strip()}\n\n{DISCLAIMER}"

