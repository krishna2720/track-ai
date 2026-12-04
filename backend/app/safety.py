"""Deterministic guard-rails applied AFTER the model answers.
Prompts can be ignored; code cannot. Anything unsafe is dropped or replaced."""
import re

from .investigation import redact_sensitive_values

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
RESOURCE_SETS = {
    "SCAM": [
        {"title": "National Cyber Crime Portal", "url": "https://cybercrime.gov.in"},
        {"title": "CERT-In", "url": "https://www.cert-in.org.in"},
        {"title": "RBI Banking Security", "url": "https://www.rbi.org.in"},
        {"title": "NPCI UPI Safety", "url": "https://www.npci.org.in"},
    ],
    "LOOKS SAFE": [
        {"title": "RBI Banking Security", "url": "https://www.rbi.org.in"},
        {"title": "NPCI UPI Safety", "url": "https://www.npci.org.in"},
        {"title": "CERT-In", "url": "https://www.cert-in.org.in"},
    ],
    "NOT SURE": [
        {"title": "National Cyber Crime Portal", "url": "https://cybercrime.gov.in"},
        {"title": "RBI Banking Security", "url": "https://www.rbi.org.in"},
        {"title": "NPCI UPI Safety", "url": "https://www.npci.org.in"},
        {"title": "CERT-In", "url": "https://www.cert-in.org.in"},
    ],
}

CONTEXTUAL_QUESTIONS = (
    (("courier", "parcel", "delivery", "customs", "package"),
     ("Were you expecting this parcel?", "Did they ask you to pay customs charges?")),
    (("investment", "invest", "returns", "profit", "trading", "crypto"),
     ("Did they promise guaranteed returns?", "Did they pressure you to invest immediately?")),
    (("police", "arrest", "cbi", "digital arrest", "trai"),
     ("Did they threaten to arrest you?", "Did they ask you to stay on the call?")),
    (("qr", "scan code", "scan a code"),
     ("Did they ask you to scan the QR code?", "Did you already scan it?")),
    (("bank", "otp", "kyc", "account", "upi", "card"),
     ("Did they ask you to share an OTP?", "Did they ask you to install an app?")),
)


def _clean_action(a: str) -> bool:
    a = a.strip()
    if not a or LONG_NUMBER.search(a):
        return False
    if RISKY_ACTION.search(a) and not NEGATION.search(a):
        return False
    return True


def _fallback_question(original_input: str, history: list[dict]) -> str:
    report = original_input.lower()
    previous = {item["question"].strip().lower() for item in history}
    for keywords, questions in CONTEXTUAL_QUESTIONS:
        if any(keyword in report for keyword in keywords):
            for question in questions:
                if question.lower() not in previous:
                    return question
            break
    return SAFE_QUESTION


def sanitize_result(data: dict, can_ask: bool, original_input: str, history: list[dict]) -> dict:
    """Turn raw model JSON into a safe, schema-valid response."""
    try:
        conf = max(0, min(100, int(data.get("confidence", 50))))
    except (TypeError, ValueError):
        conf = 50

    label = str(data.get("classification", "")).strip().upper()
    valid_label = label in LABELS
    if can_ask and (conf <= 90 or not valid_label):
        q = str(data.get("question", "")).strip()
        asked_about_sensitive_data = (
            ASK_SENSITIVE.search(q)
            and not re.search(r"\b(did|do|does|has|have)\s+(they|someone|the caller|the message|the bank|the sender)\b", q, re.I)
        )
        if (not q.endswith("?") or len(q) > 200 or asked_about_sensitive_data or LONG_NUMBER.search(q)
                or q.lower() in {item["question"].strip().lower() for item in history}):
            q = _fallback_question(original_input, history)
        return {"type": "followup", "question": q, "current_confidence": conf}

    if not valid_label:
        label = "NOT SURE"
    reason = redact_sensitive_values(str(data.get("reason", "")).strip())[:280] or \
        "There is not enough information to be certain about this message."
    actions = [
        redact_sensitive_values(str(a).strip())
        for a in (data.get("actions") or []) if _clean_action(str(a))
    ][:4]
    if not actions:
        actions = list(DEFAULT_ACTIONS[label])
    if label == "SCAM" and not any("1930" in a for a in actions):
        actions.append(HELPLINE)

    return {"type": "final", "classification": label, "confidence": conf, "reason": reason,
            "actions": actions, "officialResources": RESOURCE_SETS[label]}
