import unittest

from backend.app.investigation import (
    build_report,
    is_report_request,
    redact_sensitive_values,
    urgent_guidance,
)


class InvestigationReportTests(unittest.TestCase):
    def test_report_intent_does_not_capture_regular_payment_questions(self):
        self.assertTrue(is_report_request("Generate Summary"))
        self.assertTrue(is_report_request("Create my report"))
        self.assertTrue(is_report_request("Summarize everything"))
        self.assertFalse(is_report_request("Should I make a payment?"))
        self.assertFalse(is_report_request("What should I do now?"))

    def test_volunteered_secret_values_are_redacted(self):
        result = redact_sensitive_values(
            "I shared OTP 123456, password: hunter123, and account number 123456789012."
        )
        self.assertNotIn("123456", result)
        self.assertNotIn("hunter123", result)
        self.assertIn("[REDACTED]", result)

    def test_report_distinguishes_amounts_from_confirmed_loss(self):
        result = {
            "classification": "NOT SURE",
            "confidence": 55,
            "reason": "It is not clear whether a payment was made.",
            "actions": ["Do not share any codes."],
            "officialResources": [],
        }
        report = build_report(
            "The message said to pay Rs 500. I shared OTP 123456.",
            "screenshot",
            [],
            [],
            result,
            [],
        )
        sections = {section["heading"]: section["content"] for section in report["sections"]}
        self.assertEqual(len(sections), 18)
        self.assertEqual(report["reportType"], "Uncertainty assessment")
        self.assertIn("loss was not confirmed", sections["4. Money Lost"])
        self.assertIn("Reported shared", sections["13. Sensitive Information Shared"])
        self.assertNotIn("123456", str(report))

    def test_report_confirms_only_explicitly_reported_payment(self):
        result = {
            "classification": "SCAM",
            "confidence": 96,
            "reason": "A payment request is suspicious.",
            "actions": ["Call 1930."],
            "officialResources": [],
        }
        report = build_report("I paid Rs 500 by UPI.", "voice", [], [], result, [])
        sections = {section["heading"]: section["content"] for section in report["sections"]}
        self.assertIn("Paid/lost amount reported: 500", sections["4. Money Lost"])
        self.assertIn("UPI", sections["5. Payment Method"])

    def test_urgent_payment_advice_uses_official_1930_channel(self):
        advice = urgent_guidance("I paid")
        self.assertIn("1930", advice)
        self.assertIn("official", advice)


if __name__ == "__main__":
    unittest.main()
