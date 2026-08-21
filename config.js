/* ============================================================
   PORTAL CONFIG
   Replace WEBHOOK_URL with your n8n Production Webhook URL.
   One webhook receives all three form types; the n8n workflow
   should have a Switch node on "formType" to route each
   submission to the correct Google Sheet tab.

   IMPORTANT (CORS): in the n8n Webhook node, under
   "Response" / "Options", add your portal's origin to
   Allowed Origins (or use "*" for testing), otherwise the
   browser will block the fetch() call below.
   ============================================================ */
// const WEBHOOK_URL = "https://nachiketselfwork.app.n8n.cloud/webhook/8d6a2d17-477a-4ee0-8f3c-b12dee022b21";
const WEBHOOK_URL = "https://nachiketselfwork.app.n8n.cloud/webhook-test/8d6a2d17-477a-4ee0-8f3c-b12dee022b21";

/**
 * Posts a JSON payload to the n8n webhook and returns the parsed
 * response (n8n should respond with { ok: true, recordId, ... }).
 */
async function submitToWebhook(payload) {
  const res = await fetch(WEBHOOK_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error(`Server responded with ${res.status}`);
  }
  // Tolerate n8n workflows that respond with plain text instead of JSON
  const text = await res.text();
  try {
    return JSON.parse(text);
  } catch {
    return { ok: true, raw: text };
  }
}

/** Generates a simple client-side reference ID shown to the user before the sheet's own ID exists. */
function draftRef(prefix) {
  const stamp = new Date();
  const y = stamp.getFullYear();
  const m = String(stamp.getMonth() + 1).padStart(2, "0");
  const d = String(stamp.getDate()).padStart(2, "0");
  const rand = Math.floor(1000 + Math.random() * 9000);
  return `${prefix}-${y}${m}${d}-${rand}`;
}

/** Basic shared validators */
const validators = {
  required: (v) => v.trim().length > 0,
  email: (v) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.trim()),
  phone: (v) => /^[0-9+\-\s()]{7,15}$/.test(v.trim()),
  nonNegative: (v) => v === "" || Number(v) >= 0,
  percent: (v) => v === "" || (Number(v) >= 0 && Number(v) <= 100),
};

/** Wires up a field for validation: shows/hides .error-msg via the field's rules. */
function validateField(fieldEl, rules) {
  const input = fieldEl.querySelector("input,select,textarea");
  const value = input.value;
  const failed = rules.find((r) => !validators[r](value));
  fieldEl.classList.toggle("error", Boolean(failed));
  return !failed;
}
