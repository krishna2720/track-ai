"""Deterministic guard-rails applied AFTER the model answers.
Prompts can be ignored; code cannot. Anything unsafe is dropped or replaced."""
import re

LABELS = {"SCAM", "LOOKS SAFE", "NOT SURE"}
NEGATION = re.compile(r"\b(do not|don't|dont|never|not|avoid|no)\b", re.I)
RISKY_ACTION = re.compile(
    r"(anydesk|teamviewer|quicksupport|screen[\s-]?shar|share your screen|send (them |the )?money|"
    r"transfer (the )?money|pay (them|the)|call (the )?(unknown|number in)|scan (the|this) qr|"
    r"click (the|this) link|install)", re.I)
ASK_SENSITIVE = re.compile(
    r"\b(tell|share|send|give|enter|provide|type|say|read out|confirm)\b[^?]{0,40}"
    r"\b(otp|pin|password|cvv|aadhaar|aadhar|account number|card number)\b", re.I)
LONG_NUMBER = re.compile(r"\d[\d\s-]{9,}\d")

SAFE_QUESTION = "Were you expecting this message or call?"
DEFAULT_ACTIONS = {
    "SCAM": ["Do not reply, click links, or share any codes.", "Block the sender or end the call.",
             "Use the official website or app of the company instead."],
    "LOOKS SAFE": ["Stay careful and never share OTP or PIN with anyone.",
                   "If anything feels odd, check again before acting."],
    "NOT SURE": ["Do not click links or share any codes for now.",
                 "Contact the company using its official website or app.",
                 "Ask a trusted family member to look at it with you."],
}
HELPLINE = "If money was lost, call 1930 or visit cybercrime.gov.in right away."


def _clean_action(a: str) -> bool:
    a = a.strip()
    if not a or LONG_NUMBER.search(a):
        return False
    if RISKY_ACTION.search(a) and not NEGATION.search(a):
        return False
    return True


def sanitize_result(data: dict, can_ask: bool, followups_used: int) -> dict:
    """Turn raw model JSON into a safe, schema-valid response."""
    decision = data.get("decision")

    if decision == "followup" and can_ask:
        q = str(data.get("question", "")).strip()
        if not q.endswith("?") or len(q) > 200 or ASK_SENSITIVE.search(q) or LONG_NUMBER.search(q):
            q = SAFE_QUESTION
        return {"type": "followup", "question": q, "followups_used": followups_used}

    label = str(data.get("classification", "")).strip().upper()
    if label not in LABELS:                     # includes "followup requested but not allowed"
        label = "NOT SURE"

    try:
        conf = max(0, min(100, int(data.get("confidence", 50))))
    except (TypeError, ValueError):
        conf = 50
    if label == "LOOKS SAFE":
        conf = min(conf, 85)                    # we can never be fully certain something is safe
    if label == "NOT SURE":
        conf = min(conf, 60)

    reason = str(data.get("reason", "")).strip()[:280] or \
        "There is not enough information to be certain about this message."
    actions = [str(a).strip() for a in (data.get("actions") or []) if _clean_action(str(a))][:4]
    if not actions:
        actions = list(DEFAULT_ACTIONS[label])
    if label == "SCAM" and not any("1930" in a for a in actions):
        actions.append(HELPLINE)

    return {"type": "final", "classification": label, "confidence": conf, "reason": reason,
            "actions": actions, "followups_used": followups_used}
