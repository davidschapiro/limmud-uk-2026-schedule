import { json } from "../_lib/http.js";

// Sessions a person marked as attended. Private: no other endpoint reads these keys.
// KV layout: "went:<email>" -> { marks: { sessionId: { on, t } }, updatedAt }
// Kept apart from "user:<email>" so saving stars and saving marks can't overwrite each other.
// `t` is when the mark was set (ms). For each session the newest mark wins, so devices merge.
const keyFor = (email) => `went:${email}`;
const MAX_MARKS = 800;

const load = async (env, email) => (await env.FAVS.get(keyFor(email), "json"))?.marks || {};

export async function onRequestGet({ env, data }) {
  return json({ marks: await load(env, data.email) });
}

export async function onRequestPut({ request, env, data }) {
  let body;
  try { body = await request.json(); } catch { return json({ error: "bad_json" }, 400); }
  const given = body?.marks;
  if (!given || typeof given !== "object" || Array.isArray(given)) return json({ error: "bad_marks" }, 400);
  const entries = Object.entries(given);
  if (entries.length > MAX_MARKS || !entries.every(([id, m]) => /^\d{1,9}$/.test(id) && m && typeof m.on === "boolean" && Number.isSafeInteger(m.t) && m.t > 0))
    return json({ error: "bad_marks" }, 400);

  const marks = await load(env, data.email);
  let changed = false;
  for (const [id, m] of entries) {
    if (marks[id] && marks[id].t >= m.t) continue;
    marks[id] = { on: m.on, t: m.t };
    changed = true;
  }
  if (Object.keys(marks).length > MAX_MARKS) return json({ error: "too_many_marks" }, 400);
  if (changed) await env.FAVS.put(keyFor(data.email), JSON.stringify({ marks, updatedAt: new Date().toISOString() }));
  return json({ marks });
}
