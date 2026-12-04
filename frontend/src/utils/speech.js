const LEAD = {
  SCAM: "This looks like a scam.",
  "LOOKS SAFE": "This looks safe.",
  "NOT SURE": "I am not sure about this one.",
};
const trim = (s) => s.replace(/[.\s]+$/, "");

// Text spoken automatically for every final result.
export function buildSpeech({ classification, reason, actions, spokenSummary }) {
  if (spokenSummary) return spokenSummary;
  return `${LEAD[classification]} ${trim(reason)}. What you should do. ${actions.map(trim).join(". ")}.`;
}
