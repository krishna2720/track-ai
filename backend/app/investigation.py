"""Facts-only investigation reports and safe handling of volunteered details."""
import re


_SECRET_PATTERNS = (
    re.compile(r"\b(otp|one[- ]time password|pin|cvv|security code)\b\s*(?:(?:is|was|:|=)\s*)?(\d{3,8})\b", re.I),
    re.compile(r"\b(password|passcode)\b\s*(?:is|:|=)\s*([^\s,;]{3,})", re.I),
    re.compile(r"\b(password|passcode)\b\s+([A-Za-z0-9!@#$%^&*_+-]{4,})", re.I),
    re.compile(r"\b(account|card)\s*(?:number|no\.?)\b\s*(?:is|:|=)?\s*(\d[\d -]{7,}\d)", re.I),
)
_MONEY = re.compile(
    r"(?:₹\s*[\d,]+(?:\.\d{1,2})?|\b(?:INR|Rs\.?)\s*[\d,]+(?:\.\d{1,2})?"
    r"|\b(?:paid|lost|transferred|sent)\s+(?:about\s+)?(?:₹|INR|Rs\.?)?\s*[\d,]+(?:\.\d{1,2})?)",
    re.I,
)
_AMOUNT_VALUE = r"[\d,]+(?:\.\d{1,2})?"
_PAID_AMOUNT = re.compile(
    rf"\b(?:paid|lost|transferred|sent)\s+(?:about\s+)?(?:₹|INR|Rs\.?)?\s*({_AMOUNT_VALUE})\b",
    re.I,
)
_CURRENCY_LOSS = re.compile(
    rf"(?:₹|INR|Rs\.?)\s*({_AMOUNT_VALUE})\s*(?:was\s+)?(?:lost|paid|transferred|sent)\b",
    re.I,
)
_UPI = re.compile(r"\bUPI(?:\s*(?:ID|VPA))?\s*[:=]?\s*([\w.-]+@[\w.-]+)", re.I)
_EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
_URL = re.compile(r"\b(?:https?://|www\.)[^\s<>\"']+", re.I)
_LABELLED_PHONE = re.compile(
    r"\b(?:phone|mobile|contact)(?:\s*(?:number|no\.?))?\s*[:=-]?\s*"
    r"(\+?91[\s-]?)?[6-9]\d{9}\b",
    re.I,
)
_REFERENCE = re.compile(
    r"\b(?:UTR|RRN|transaction\s*(?:ID|reference)|txn\s*(?:ID|ref))\s*[:#=-]?\s*([A-Z0-9-]{6,})",
    re.I,
)
_COURIER = re.compile(
    r"\b(?:India Post|Blue Dart|Delhivery|DTDC|Ecom Express|Shadowfax|FedEx|DHL|UPS|XpressBees)\b",
    re.I,
)
_AMOUNT_WITHOUT_CURRENCY = re.compile(
    r"\b(?:paid|lost|transferred|sent)\s+(?:about\s+)?([\d,]+(?:\.\d{1,2})?)\b", re.I
)
_REPORT_REQUEST = re.compile(
    r"\b(summary|summari[sz](?:e|ing)|export|complaint|report)\b", re.I
)
_REPORT_ONLY_COMMAND = re.compile(
    r"^\s*(?:(?:generate|create|make|give me|export)\s+)?"
    r"(?:(?:a|my|the)\s+)?"
    r"(?:summary|summari[sz](?:e|ing)(?:\s+(?:everything|all|the incident))?|report|complaint|export)"
    r"(?:\s+please)?[.! ]*\s*$",
    re.I,
)


def redact_sensitive_values(text: str) -> str:
    """Keep incident context while removing volunteered secrets from retained memory."""
    redacted = text
    for pattern in _SECRET_PATTERNS:
        redacted = pattern.sub(lambda match: f"{match.group(1)} [REDACTED]", redacted)
    return redacted[:4000]


def is_report_request(message: str) -> bool:
    return bool(_REPORT_REQUEST.search(message))


def _unique(values: list[str], limit: int = 8) -> list[str]:
    found = []
    for value in values:
        clean = value.strip().rstrip(".,);]")
        if clean and clean not in found:
            found.append(clean)
        if len(found) >= limit:
            break
    return found


def _shared_status(text: str, secret: str) -> str:
    name = re.escape(secret)
    negative = re.search(
        rf"\b(?:did not|didn't|never|not)\b.{{0,35}}\b(?:share|give|send|enter|tell|reveal)\b.{{0,25}}\b{name}\b"
        rf"|\b{name}\b.{{0,25}}\b(?:was not|wasn't|not)\s+shared\b",
        text, re.I,
    )
    if negative:
        return "User reports it was not shared."
    positive = re.search(
        rf"\b(?:i|we|my father|my mother|my parent)\b.{{0,35}}\b(?:shared|gave|sent|entered|told|revealed)\b"
        rf".{{0,25}}\b{name}\b|\b{name}\b.{{0,25}}\b(?:i|we)\s+(?:shared|gave|sent|entered|revealed)\b",
        text, re.I,
    )
    return "Reported shared; value omitted." if positive else "Not stated."


def _incident_type(text: str) -> str:
    categories = (
        (("courier", "parcel", "delivery", "customs"), "Courier or parcel"),
        (("investment", "invest", "trading", "guaranteed returns"), "Investment"),
        (("police", "arrest", "digital arrest", "cbi"), "Impersonation or threat"),
        (("qr code", "qr", "upi collect"), "QR or payment request"),
        (("bank", "otp", "kyc", "account", "upi"), "Banking or payment"),
        (("job offer", "work from home", "recruitment"), "Job offer"),
        (("lottery", "prize", "winner"), "Prize or lottery"),
    )
    lowered = text.lower()
    for terms, category in categories:
        if any(term in lowered for term in terms):
            return f"Potential {category.lower()} (based on reported terms; not independently verified)."
    return "Not explicitly identified in the information shared."


def build_report(
    original_input: str,
    source: str,
    conversation_history: list[dict],
    chat_history: list[dict],
    result: dict,
    timeline: list[dict],
) -> dict:
    """Build a report only from stored user statements and the final assessment."""
    notes = [redact_sensitive_values(original_input)]
    notes.extend(redact_sensitive_values(item["answer"]) for item in conversation_history)
    notes.extend(
        redact_sensitive_values(item["content"])
        for item in chat_history
        if item.get("role") == "user" and not _REPORT_ONLY_COMMAND.fullmatch(item.get("content", ""))
    )
    full_text = "\n".join(notes)
    lowered = full_text.lower()
    label = result["classification"]
    reason = redact_sensitive_values(result["reason"])

    amounts = _unique(_MONEY.findall(full_text))
    if not amounts:
        amounts = _unique(_AMOUNT_WITHOUT_CURRENCY.findall(full_text))
    paid_amounts = _unique(_PAID_AMOUNT.findall(full_text) + _CURRENCY_LOSS.findall(full_text))
    payment_reported = bool(re.search(
        r"\b(?:i|we|my father|my mother|my parent)\b.{0,35}\b(?:paid|sent|transferred)\b"
        r"|\b(?:money|payment)\b.{0,20}\b(?:was deducted|was sent|was transferred)\b",
        lowered,
    ))
    methods = [
        method for pattern, method in (
            (r"\bupi\b", "UPI"),
            (r"\bcredit card\b|\bdebit card\b|\bcard\b", "Card"),
            (r"\bnet banking\b|\binternet banking\b", "Net banking"),
            (r"\bbank transfer\b|\bneft\b|\brtgs\b|\bimps\b", "Bank transfer"),
            (r"\bwallet\b|\bpaytm\b", "Digital wallet"),
        ) if re.search(pattern, lowered)
    ]
    bank_names = _unique(re.findall(
        r"\b(?:SBI|State Bank of India|HDFC|ICICI|Axis|Kotak|Punjab National Bank|PNB|"
        r"Bank of Baroda|Canara Bank|Union Bank|IDFC First|Yes Bank)\b",
        full_text, re.I,
    ))
    upi_ids = _unique(_UPI.findall(full_text))
    references = _unique(_REFERENCE.findall(full_text))
    phones = _unique(match.group(0) for match in _LABELLED_PHONE.finditer(full_text))
    emails = _unique(_EMAIL.findall(full_text))
    links = _unique(_URL.findall(full_text))
    couriers = _unique(_COURIER.findall(full_text))
    whatsapp_numbers = phones if re.search(r"\bwhats?app\b", lowered) else []
    qrs = "QR code was mentioned; whether it was scanned is not stated."
    if re.search(r"\b(?:i|we|my father|my mother)\b.{0,25}\b(?:scanned|scan(?:ned)? it)\b.{0,25}\bqr\b|\b(?:i|we)\s+scanned\s+(?:the\s+)?qr\b", lowered):
        qrs = "User reports scanning the QR code."
    elif re.search(r"\b(?:asked|told|requested)\b.{0,30}\bscan\b.{0,20}\bqr\b|\bqr\b.{0,30}\bscan\b", lowered):
        qrs = "A request to scan a QR code was reported."
    elif "qr" not in lowered:
        qrs = "Not mentioned."

    safe_result = {
        "SCAM": "Cyber incident summary",
        "LOOKS SAFE": "Verification report",
        "NOT SURE": "Uncertainty assessment",
    }[label]
    incident_overview = f"Assessment: {label} ({result['confidence']}% confidence). {reason}"
    if label == "LOOKS SAFE":
        incident_overview += " This is not a guarantee; verify the sender independently."
    elif label == "NOT SURE":
        incident_overview += " Available details do not support a definite classification."

    known_time = re.search(
        r"\b(?:today|yesterday|this morning|last night|at \d{1,2}(?::\d{2})?\s*(?:am|pm)?)\b",
        full_text, re.I,
    )
    reported_time = known_time.group(0) if known_time else "Not shared."
    questions_answered = [
        f"{item['question']} — {redact_sensitive_values(item['answer'])}"
        for item in conversation_history
    ]
    if not questions_answered:
        questions_answered = ["No follow-up questions were needed or answered."]

    missing = []
    if not paid_amounts:
        missing.append("Whether money was lost and the amount")
    method_used = bool(methods and re.search(
        r"\b(?:paid|sent|transferred|used|made a payment)\b.{0,35}"
        r"\b(?:upi|credit card|debit card|card|net banking|bank transfer|neft|rtgs|imps|wallet|paytm)\b",
        lowered,
    ))
    if not method_used:
        missing.append("Payment method used")
    if not references:
        missing.append("Transaction reference")
    if not bank_names:
        missing.append("Bank name")
    if not upi_ids:
        missing.append("UPI ID, if relevant")
    if not known_time:
        missing.append("Approximate incident time")

    sensitive = "; ".join(
        f"{name}: {_shared_status(full_text, term)}"
        for name, term in (
            ("OTP", "otp"),
            ("PIN", "pin"),
            ("Password", "password"),
            ("CVV", "cvv"),
            ("Card details", "card details"),
            ("Card number", "card number"),
        )
    )
    evidence = []
    if source == "screenshot":
        evidence.append("Screenshot submitted; extracted text was used for analysis.")
    else:
        evidence.append("Voice transcript available; no audio recording is stored.")
    if links:
        evidence.append("Link(s) were present in the information shared.")
    if "qr" in lowered:
        evidence.append("QR code was mentioned.")
    evidence.append("Messages or statements shared in this session.")
    courier_mentioned = bool(re.search(r"\b(courier|parcel|delivery)\b", lowered))
    courier_detail = ", ".join(couriers) if couriers else (
        "Service mentioned; name not confirmed." if courier_mentioned else "Not mentioned."
    )

    actions_taken = []
    action_checks = (
        (r"\b(?:called|contacted|reported to)\b.{0,20}\b1930\b", "Called 1930"),
        (r"\b(?:called|contacted|informed|spoke to)\b.{0,25}\b(?:bank|customer care)\b", "Contacted the bank"),
        (r"\b(?:blocked|cancelled|froze)\b.{0,25}\b(?:card|account)\b", "Blocked or froze a card/account"),
        (r"\b(?:changed|reset)\b.{0,20}\bpassword\b", "Changed a password"),
        (r"\b(?:filed|registered|submitted)\b.{0,20}\b(?:complaint|report)\b", "Filed a complaint"),
    )
    for pattern, description in action_checks:
        if re.search(pattern, lowered):
            actions_taken.append(description)
    if not actions_taken:
        actions_taken = ["No action has been reported in this conversation."]

    recommendations = list(result.get("actions", []))
    if label == "LOOKS SAFE":
        recommendations.append("Verify the sender and any link using the organisation's official website or app.")
    if label == "NOT SURE":
        recommendations.extend([
            "Do not share OTPs, PINs, passwords, or payment details while checking.",
            "Contact the organisation using its official website or customer-care details.",
        ])
    if not recommendations:
        recommendations = ["If money was lost, call 1930 and contact your bank using its official customer-care number."]

    claim_sentences = [
        sentence.strip()
        for sentence in re.split(r"[\n.!?]+", full_text)
        if re.search(r"\b(claimed|claiming|said|threatened|promised|asked me to|told me to)\b", sentence, re.I)
    ]
    claim_summary = "; ".join(_unique(claim_sentences, 4)) or "No specific claim was separately identified."
    timeline_text = [f"{event['timestamp']}: {event['title']} — {event['detail']}" for event in timeline]
    if not timeline_text:
        timeline_text = ["No timeline events were recorded."]

    known_facts = "\n".join(f"- {note}" for note in _unique(notes, 12)) or "No details shared."
    possible_risks = f"- {label}: {reason}\n- This is an AI assessment based on the information provided, not a confirmed investigation."
    sections = [
        ("1. Incident Overview", incident_overview),
        ("2. Timeline", f"Reported incident time: {reported_time}\n" + "\n".join(timeline_text)),
        ("3. Incident Type", _incident_type(full_text)),
        ("4. Money Lost",
         f"Paid/lost amount reported: {', '.join(paid_amounts)}." if paid_amounts else
         "Payment reported; amount not shared." if payment_reported else
         f"Amounts mentioned, but a loss was not confirmed: {', '.join(amounts)}." if amounts else
         "No amount shared."),
        ("5. Payment Method",
         f"Methods mentioned (use not independently confirmed): {', '.join(methods)}."
         if methods else "Not shared."),
        ("6. Transaction Details", "; ".join(_unique([
            sentence for sentence in re.split(r"[\n.!?]+", full_text)
            if re.search(r"\b(?:transaction|payment|transfer|paid|sent)\b", sentence, re.I)
        ])) or "Not shared."),
        ("7. Bank Details",
         f"Bank name(s) mentioned; account ownership not confirmed: {', '.join(bank_names)}."
         if bank_names else "Bank name not shared."),
        ("8. UPI Details", ", ".join(upi_ids) if upi_ids else "UPI ID not shared."),
        ("9. Reference Number", ", ".join(references) if references else "Not shared."),
        ("10. Scammer Contact", "\n".join([
            f"Phone number(s) mentioned; ownership not inferred: {', '.join(phones) if phones else 'Not shared.'}",
            f"WhatsApp number(s) mentioned; ownership not inferred: {', '.join(whatsapp_numbers) if whatsapp_numbers else 'Not shared.'}",
            f"Email: {', '.join(emails) if emails else 'Not shared.'}",
            f"Courier: {courier_detail}",
            f"Website(s) mentioned: {', '.join(links) if links else 'Not shared.'}",
            f"Links: {', '.join(links) if links else 'Not shared.'}",
            f"QR: {qrs}",
        ])),
        ("11. Conversation Summary", "\n".join(questions_answered)),
        ("12. What Happened", "\n".join(notes) if any(notes) else "No details shared."),
        ("13. Sensitive Information Shared", sensitive),
        ("14. Evidence Available", "\n".join(evidence)),
        ("15. Actions Already Taken", "; ".join(actions_taken)),
        ("16. Recommended Next Steps", "\n".join(f"- {item}" for item in _unique(recommendations, 6))),
        ("17. Official Resources", "\n".join(
            f"{item['title']}: {item['url']}" for item in result.get("officialResources", [])
        ) or "Use cybercrime.gov.in or official bank customer care."),
        ("18. Important Notes",
         f"Known facts (as reported):\n{known_facts}\n"
         f"Possible risks:\n{possible_risks}\n"
         f"Missing information: {', '.join(missing) if missing else 'No specific gaps identified.'}\n"
         f"Remaining doubts: {', '.join(missing) if missing else 'None identified from the shared details.'}\n"
         f"Reported claims: {claim_summary}\n"
         "Secret values are redacted; missing items are not inferred."),
    ]
    return {
        "title": "Cyber Incident Summary",
        "reportType": safe_result,
        "classification": label,
        "sections": [{"heading": heading, "content": content} for heading, content in sections],
    }


def urgent_guidance(message: str) -> str:
    lowered = message.lower()
    paid = re.search(r"\b(paid|sent money|transferred money|made a payment|money is gone)\b", lowered)
    shared = re.search(r"\b(shared|gave|sent|entered|revealed)\b.{0,30}\b(otp|pin|password|cvv|card details)\b", lowered)
    clicked = re.search(r"\b(clicked|opened|tapped)\b.{0,30}\b(link|website|attachment)\b", lowered)
    if paid:
        return (
            "Because you report sending money, call 1930 promptly and contact your bank using the official "
            "customer-care number on your passbook, card, or bank website. Keep any transaction reference private."
        )
    if shared:
        return (
            "Because you report sharing a security detail, contact your bank using its official customer-care "
            "number now and ask them to secure the affected account or card. Do not send the secret value here."
        )
    if clicked:
        return (
            "Stop interacting with the page. Do not enter more details or download anything. Verify the message "
            "through the organisation's official website or customer care."
        )
    return ""
