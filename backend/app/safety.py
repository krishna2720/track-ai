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
HINDI_WORDS = re.compile(
    r"\b(mujhe|mere|mera|meri|aaya|aayi|aaye|tha|thi|hain|hai|ne|ko|ka|ki|ke|se|"
    r"unhone|bola|boli|maanga|maangi|maang|karo|karne|ho jayega|wale|wali|"
    r"paise|aap|kya|mujhse|usne|nahi|na|lagta|lagti|karein|kijiye|bhejein|"
    r"ya|aur|gaya|gayi|jaankari|diye|diya)\b",
    re.I,
)
LANGUAGE_QUESTIONS = (
    (("courier", "parcel", "delivery", "customs", "package", "कूरियर", "पार्सल", "डिलीवरी", "सीमा शुल्क"), {
        "English": ("Were you expecting this parcel?", "Did they ask you to pay customs charges?"),
        "Hindi": ("क्या आप इस पार्सल का इंतज़ार कर रहे थे?", "क्या उन्होंने सीमा शुल्क मांगा था?"),
        "Hinglish": ("Kya aap parcel expect kar rahe the?", "Kya unhone customs charge pay karne ko kaha tha?"),
    }),
    (("investment", "invest", "returns", "profit", "trading", "crypto", "निवेश", "मुनाफा", "रिटर्न"), {
        "English": ("Did they promise guaranteed returns?", "Did they pressure you to invest immediately?"),
        "Hindi": ("क्या उन्होंने पक्के मुनाफ़े का वादा किया था?", "क्या उन्होंने तुरंत निवेश करने का दबाव डाला?"),
        "Hinglish": ("Kya unhone guaranteed returns ka promise kiya tha?", "Kya unhone turant invest karne ka pressure dala?"),
    }),
    (("police", "arrest", "cbi", "digital arrest", "trai", "पुलिस", "गिरफ्तार", "गिरफ्तारी"), {
        "English": ("Did they threaten to arrest you?", "Did they ask you to stay on the call?"),
        "Hindi": ("क्या उन्होंने आपको गिरफ्तार करने की धमकी दी?", "क्या उन्होंने आपको कॉल पर बने रहने को कहा?"),
        "Hinglish": ("Kya unhone arrest karne ki dhamki di?", "Kya unhone call par bane rehne ko kaha?"),
    }),
    (("qr", "scan code", "scan a code", "क्यूआर", "क्यू आर"), {
        "English": ("Did they ask you to scan the QR code?", "Did you already scan it?"),
        "Hindi": ("क्या उन्होंने आपसे QR कोड स्कैन करने को कहा?", "क्या आपने QR कोड स्कैन किया?"),
        "Hinglish": ("Kya unhone QR code scan karne ko kaha?", "Kya aapne QR code scan kar liya?"),
    }),
    (("bank", "otp", "kyc", "account", "upi", "card", "बैंक", "ओटीपी", "केवाईसी", "खाता", "यूपीआई"), {
        "English": ("Did they ask you to share an OTP?", "Did they ask you to install an app?"),
        "Hindi": ("क्या उन्होंने आपसे OTP मांगा था?", "क्या उन्होंने आपसे ऐप इंस्टॉल करने को कहा?"),
        "Hinglish": ("Kya unhone aapse OTP share karne ko kaha?", "Kya unhone app install karne ko kaha?"),
    }),
)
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

def _clean_action(a: str) -> bool:
    a = a.strip()
    if not a or LONG_NUMBER.search(a):
        return False
    if RISKY_ACTION.search(a) and not NEGATION.search(a):
        return False
    return True


def _is_english(text: str) -> bool:
    return not re.search(r"[\u0900-\u097f]", text) and not HINDI_WORDS.search(text)


def _language_style(data: dict, original_input: str, history: list[dict]) -> str:
    provided = str(data.get("user_language", "")).strip().casefold()
    if provided in {"hindi", "english", "hinglish"}:
        return provided.capitalize()

    text = " ".join([original_input, *(item["answer"] for item in history)])
    if re.search(r"[\u0900-\u097f]", text):
        return "Hindi"
    if HINDI_WORDS.search(text):
        return "Hinglish"
    if str(data.get("speech_language", "")).casefold() == "hi-in":
        return "Hinglish"
    return "English"


def _fallback_question(original_input: str, history: list[dict], language: str) -> str:
    report = original_input.lower()
    previous = {item["question"].strip().lower() for item in history}
    for keywords, language_questions in LANGUAGE_QUESTIONS:
        if any(keyword in report for keyword in keywords):
            questions = language_questions[language]
            for question in questions:
                if question.lower() not in previous:
                    return question
            break
    return {
        "English": SAFE_QUESTION,
        "Hindi": "क्या आप इस संदेश या कॉल की उम्मीद कर रहे थे?",
        "Hinglish": "Kya aap is message ya call expect kar rahe the?",
    }[language]


def sanitize_result(data: dict, can_ask: bool, original_input: str, history: list[dict]) -> dict:
    """Turn raw model JSON into a safe, schema-valid response."""
    language = _language_style(data, original_input, history)
    speech_language = "en-IN" if language == "English" else "hi-IN"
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
            q = _fallback_question(original_input, history, language)
        return {
            "type": "followup",
            "question": q,
            "current_confidence": conf,
            "userLanguage": language,
            "speechLanguage": speech_language,
        }

    if not valid_label:
        label = "NOT SURE"
    reason = redact_sensitive_values(str(data.get("reason", "")).strip())[:280]
    if not reason or not _is_english(reason):
        reason = "There is not enough information to be certain about this message."
    actions = [
        redact_sensitive_values(str(a).strip())
        for a in (data.get("actions") or []) if _clean_action(str(a))
    ][:4]
    if not actions or any(not _is_english(action) for action in actions):
        actions = list(DEFAULT_ACTIONS[label])
    if label == "SCAM" and not any("1930" in a for a in actions):
        actions.append(HELPLINE)

    spoken_summary = redact_sensitive_values(str(data.get("spoken_summary", "")).strip())[:1000]
    if (not spoken_summary or LONG_NUMBER.search(spoken_summary)
            or ASK_SENSITIVE.search(spoken_summary)
            or any(RISKY_ACTION.search(item) and not NEGATION.search(item) for item in spoken_summary.split(". "))):
        spoken_summary = _fallback_spoken_summary(label, language)

    return {"type": "final", "classification": label, "confidence": conf, "reason": reason,
            "actions": actions, "officialResources": RESOURCE_SETS[label],
            "userLanguage": language, "speechLanguage": speech_language,
            "spokenSummary": spoken_summary}


def _fallback_spoken_summary(label: str, language: str) -> str:
    summaries = {
        "English": {
            "SCAM": "This looks like a scam. Do not share codes or send money. If money was lost, call 1930.",
            "LOOKS SAFE": "This looks safe based on the details shared, but it is not guaranteed. Verify through an official channel.",
            "NOT SURE": "There is not enough information to be certain. Verify through an official channel before acting.",
        },
        "Hindi": {
            "SCAM": "यह स्कैम लगता है। OTP या PIN साझा न करें और पैसे न भेजें। पैसे गए हों तो 1930 पर कॉल करें।",
            "LOOKS SAFE": "दी गई जानकारी के हिसाब से यह सुरक्षित लगता है, लेकिन इसकी गारंटी नहीं है। आधिकारिक माध्यम से पुष्टि करें।",
            "NOT SURE": "अभी निश्चित होने के लिए जानकारी कम है। कोई कदम उठाने से पहले आधिकारिक माध्यम से पुष्टि करें।",
        },
        "Hinglish": {
            "SCAM": "Yeh scam lagta hai. OTP ya PIN share na karein aur paise transfer na karein. Paise gaye hon to 1930 par call karein.",
            "LOOKS SAFE": "Di gayi details ke hisaab se yeh safe lagta hai, par guarantee nahi. Official channel se verify karein.",
            "NOT SURE": "Abhi sure hone ke liye details kam hain. Koi step lene se pehle official channel se verify karein.",
        },
    }
    return summaries[language][label]
