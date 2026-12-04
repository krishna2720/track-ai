// Thin API layer. Every failure becomes an Error with a friendly message and a code.
const BASE = import.meta.env.VITE_API_URL || "";

async function request(path, options) {
  let res;
  try {
    res = await fetch(`${BASE}${path}`, options);
  } catch {
    throw Object.assign(new Error("We could not connect. Please check your internet and try again."), { code: "network" });
  }
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const d = body.detail;
    const message = typeof d === "object" && d?.message ? d.message : "Something went wrong. Please try again.";
    throw Object.assign(new Error(message), { code: d?.code || "unknown" });
  }
  return body;
}

export const extractScreenshot = (file) => {
  const form = new FormData();
  form.append("file", file);
  return request("/api/extract", { method: "POST", body: form });
};

export const analyze = ({ text, source }) =>
  request("/api/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, source }),
  });

export const answerFollowUp = ({ conversationId, followupNumber, answer }) =>
  request(`/api/analyze/${encodeURIComponent(conversationId)}/answer`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ followupNumber, answer }),
  });

export const chatWithInvestigator = (conversationId, message) =>
  request(`/api/conversations/${encodeURIComponent(conversationId)}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
  });
