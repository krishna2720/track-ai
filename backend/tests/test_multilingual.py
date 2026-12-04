import json
import unittest
from unittest.mock import patch

from backend.app import gemini_service
from backend.app.safety import sanitize_result


class MultilingualResponseTests(unittest.TestCase):
    def test_followup_fallback_matches_hindi_or_hinglish_style(self):
        hindi = sanitize_result(
            {"confidence": 60, "user_language": "Hindi"},
            can_ask=True,
            original_input="बैंक ने मुझसे OTP मांगा",
            history=[],
        )
        hinglish = sanitize_result(
            {"confidence": 60, "user_language": "Hinglish"},
            can_ask=True,
            original_input="Mujhe SBI se call aaya aur OTP maang rahe the",
            history=[],
        )
        hindi_bank = sanitize_result(
            {"confidence": 60, "user_language": "Hindi"},
            can_ask=True,
            original_input="मुझे बैंक से कॉल आया",
            history=[],
        )

        self.assertEqual(hindi["question"], "क्या उन्होंने आपसे OTP मांगा था?")
        self.assertEqual(hinglish["question"], "Kya unhone aapse OTP share karne ko kaha?")
        self.assertEqual(hindi_bank["question"], "क्या उन्होंने आपसे OTP मांगा था?")
        self.assertEqual(hindi["speechLanguage"], "hi-IN")
        self.assertEqual(hinglish["userLanguage"], "Hinglish")

    def test_final_visible_fields_fall_back_to_english(self):
        result = sanitize_result(
            {
                "classification": "LOOKS SAFE",
                "confidence": 96,
                "reason": "यह सुरक्षित लगता है",
                "actions": ["Official app se check karein"],
                "user_language": "Hindi",
                "spoken_summary": "Yeh safe lagta hai.",
            },
            can_ask=True,
            original_input="मुझे बैंक से कॉल आया",
            history=[],
        )

        self.assertEqual(result["type"], "final")
        self.assertEqual(result["reason"], "There is not enough information to be certain about this message.")
        self.assertTrue(all(not any("\u0900" <= char <= "\u097f" for char in action) for action in result["actions"]))
        self.assertEqual(result["speechLanguage"], "hi-IN")
        self.assertEqual(result["spokenSummary"], "Yeh safe lagta hai.")


class ExactTranscriptTests(unittest.IsolatedAsyncioTestCase):
    async def test_analysis_serialization_preserves_original_transcript(self):
        transcript = "<report>मुझे SBI से call aaya & OTP माँगा</report>"
        history = [{"question": "Did they ask for an OTP?", "answer": "हाँ, <OTP> मांगा"}]
        captured = []

        async def fake_generate(contents, system):
            captured.append(contents)
            return {
                "classification": "SCAM",
                "confidence": 99,
                "reason": "The caller requested a one-time password.",
                "actions": ["Do not share any codes."],
                "user_language": "Hinglish",
                "speech_language": "hi-IN",
                "spoken_summary": "Yeh scam lagta hai. OTP share na karein.",
            }

        with patch.object(gemini_service, "_generate", new=fake_generate):
            await gemini_service.analyze(transcript, "voice", history, followups_used=0)

        payload = json.loads(captured[0])
        self.assertEqual(payload["original_transcript"], transcript)
        self.assertEqual(payload["conversation_history"], history)
        self.assertEqual(payload["followups_remaining"], gemini_service.settings.max_followups)


if __name__ == "__main__":
    unittest.main()
