// The Casebook's AI helper on GitHub Pages, run by Supabase as an Edge Function.
// Each team adds one OpenAI API key in Settings; it is kept encrypted in Supabase Vault
// (supabase/team_keys.sql) and only this function can read it, so the key never reaches a web page.
// The page sends a task name and the text that task needs; the instructions to the model live here,
// so the function cannot be used as a general chatbot. The page also sends its member key
// (supabase/members.sql): only the team leader may change the team's key, and each member has the
// daily limit the leader set, inside the team's own daily limit.
// On your own computer, run.py answers the same tasks with the key on that computer (local_ai.py):
// keep the instructions in both files the same.
import "jsr:@supabase/functions-js/edge-runtime.d.ts";

const MODEL = "gpt-6-luna";
const TEAM_DAILY_LIMIT = 300;   // requests per team per day, so a lost team code cannot run up the team's bill
const TEAM_CODE = /^[a-z0-9_-]{6,40}$/;

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "apikey, authorization, content-type, x-casebook-member, x-casebook-team, x-client-info",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

function reply(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { ...CORS, "Content-Type": "application/json" } });
}

function clip(value: unknown, n: number): string {
  return String(value ?? "").slice(0, n);
}

const VOICE = "You help a high school Ethics Bowl team prepare a case. Write plain, clear English that a " +
  "16-year-old understands. Be concrete and fair, and do not invent facts about the case beyond what is " +
  "given. Answer only with a JSON object in the shape asked for.";

// deno-lint-ignore no-explicit-any
type Payload = Record<string, any>;

const TASKS: Record<string, (p: Payload) => string> = {
  define: (p) => `Case: ${clip(p.case_title, 200)}
Passage where the words appear:
"""${clip(p.context, 4000)}"""
Words to explain: "${clip(p.term, 200)}"
Return {"term": the words as given, "definition": what they mean, in 1 to 3 sentences, "in_this_case": 1 or 2 sentences on why they matter for this case}.`,

  stress: (p) => {
    const steps = (Array.isArray(p.chain) ? p.chain : []).slice(0, 20)
      .map((s: unknown, i: number) => `${i + 1}. ${clip(s, 600)}`).join("\n") || "(no steps written yet)";
    return `Case: ${clip(p.case_title, 200)}
Case text:
"""${clip(p.case_text, 8000)}"""
Our team's position: "${clip(p.position, 1500) || "(not written yet)"}"
Our logic chain, step by step:
${steps}
What we think is the strongest point against us: "${clip(p.against, 1500) || "(not written yet)"}"

Stress-test this argument the way a sharp opposing team and the judges would. Check whether each step follows from the ones before it, what each step quietly assumes, and whether the steps really lead to the position.
Return {
 "verdict": one sentence on how well the argument holds up,
 "weak_links": [{"step": the step number, or 0 if it is about the position or a missing step, "problem": what is wrong, unsupported or missing, "fix": how to repair it}] (2 to 4 items, most serious first),
 "objections": [{"objection": a strong objection, "view": the ethical framework or perspective it comes from, "answer": a short hint on how the team could reply}] (2 or 3 items),
 "judge_questions": [2 or 3 questions a judge is likely to ask]
}`;
  },

  alternatives: (p) => `Case: ${clip(p.case_title, 200)}
Discussion question: "${clip(p.question, 800)}"
This passage argues from the view of ${clip(p.who, 200)}${p.label ? ` (answer: ${clip(p.label, 80)})` : ""}:
"""${clip(p.passage, 3000)}"""
${p.quote ? `Its supporting quote: "${clip(p.quote, 600)}" (${clip(p.quote_source, 200)})\n` : ""}The team selected these words: "${clip(p.selected, 1500)}"
What the team is not satisfied with: "${clip(p.complaint, 800) || "They did not say. Make it stronger and clearer."}"

Write 3 options. Each replaces the selected words only and must read naturally in their place. Whatever view an option argues from, it must still reach the same answer to the discussion question as the passage does now.
If the team's complaint asks for a particular thinker or school of thought, all 3 options must argue from it, each in a different way. Otherwise keep the passage's thinker unless the complaint asks for a change, and give the 3 options different approaches.
Every option must name the thinker it argues from (a person, not only a school of thought) and give a supporting quote by that thinker: a real, well-known passage whose exact words you are certain of, with the work it comes from. Never invent or paraphrase a quote. If the option keeps the passage's thinker and the supporting quote above still fits, give that same quote again.
If an option argues from a different thinker than the passage does now, also rewrite the whole passage so that all of it argues from that thinker and uses the new words; otherwise give null for the passage.
Return {"options": [{"text": the replacement words, "why": one short sentence on what this option does differently, "who": the thinker, "passage": null or the whole rewritten passage, "quote": {"text": the exact quote, "by": who said it, "source": the work it comes from}}]}.`,

  relate: (p) => {
    const asObject = (x: unknown): Payload => (x && typeof x === "object" && !Array.isArray(x) ? x as Payload : {});
    const who = (x: Payload) => {
      let line = clip(x.name, 120) || "(unknown)";
      if (x.idea) line += ` (key idea, as the site puts it: ${clip(x.idea, 400)})`;
      if (x.side) line += `\n  In this case they argue the side "${clip(x.side, 1500)}"`;
      return line;
    };
    const a = asObject(p.a), b = asObject(p.b);
    const ask = clip(p.ask, 300);
    // From a case page there is a case and its question; from the Thinkers page there is neither.
    const kase = p.question ? `Case: ${clip(p.case_title, 200)}\nDiscussion question: "${clip(p.question, 800)}"\n` : "";
    return `${kase}Thinker A: ${who(a)}
Thinker B: ${who(b)}
${ask ? `The team also asks: "${ask}"\n` : ""}
Explain how these two thinkers relate, for a high school Ethics Bowl team${kase ? " preparing this case" : ""}. Be accurate about history: say that one read, answered or influenced the other only if that is well established. Do not quote either thinker; describe their views in your own words.
Return {
 "connection": 1 or 2 sentences on how they are connected (influence, reply, shared tradition, or none),
 "agree": 1 or 2 sentences on where they agree,
 "disagree": 1 or 2 sentences on where they split, and why it matters,
 "in_this_case": ${kase ? "2 sentences on how that difference plays out on the discussion question" : "null"},
 "reply": 1 or 2 sentences on how ${clip(a.name, 120) || "A"} might answer ${clip(b.name, 120) || "B"} in a round,
 "answer": ${ask ? "1 to 3 sentences answering the team's own question" : "null"}
}`;
  },
};

// Call one of the database functions that only this function (the service role) may use.
async function rpc(name: string, args: Payload): Promise<{ ok: boolean; data: unknown }> {
  const url = Deno.env.get("SUPABASE_URL");
  const service = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
  if (!url || !service) return { ok: false, data: null };
  const r = await fetch(`${url}/rest/v1/rpc/${name}`, {
    method: "POST",
    headers: { apikey: service, Authorization: `Bearer ${service}`, "Content-Type": "application/json" },
    body: JSON.stringify(args),
  });
  const text = await r.text();
  try {
    return { ok: r.ok, data: text ? JSON.parse(text) : null };
  } catch {
    return { ok: r.ok, data: null };
  }
}

type Member = { id: string; team: string; name: string; leader: boolean; limit: number | null };

// Who sent this request: a member (by their member key), or a team from before members (by its code alone).
async function whoIsAsking(req: Request): Promise<{ team: string; member: Member | null } | Response> {
  const token = req.headers.get("x-casebook-member") ?? "";
  if (token) {
    const r = await rpc("casebook_member_get", { p_token: token });
    if (!r.ok) return reply(500, { error: "Could not check your team. Try again in a moment." });
    const m = r.data as Member | null;
    if (!m || !m.id) return reply(403, { error: "You are no longer in this team. Join a team again in Settings.", not_member: true });
    return { team: m.team, member: m };
  }
  const team = req.headers.get("x-casebook-team") ?? "";
  if (!TEAM_CODE.test(team)) return reply(403, { error: "Join a team (Settings, at the top right) to use the AI helper." });
  const moved = await rpc("casebook_team_has_members", { p_team: team });
  if (!moved.ok) return reply(500, { error: "Could not check your team. Try again in a moment." });
  if (moved.data === true) return reply(403, { error: "Reload the page: your team now has members and a team leader.", not_member: true });
  return { team, member: null };
}

// One AI request for this member, if the leader's limit for them and the team's daily limit allow it.
async function takeCall(team: string, member: Member | null, personal = true): Promise<Response | null> {
  if (!member) {                                            // a team from before members: the team's limit only
    const used = await countCall(team);
    if (used === null) return reply(500, { error: "Could not check today's AI use. Try again in a moment." });
    return used > TEAM_DAILY_LIMIT
      ? reply(429, { error: `Your team has used today's ${TEAM_DAILY_LIMIT} AI requests. Try again tomorrow.` }) : null;
  }
  const r = await rpc("casebook_ai_take", {
    p_team: team, p_member: member.id, p_member_limit: personal ? member.limit : null, p_team_limit: TEAM_DAILY_LIMIT,
  });
  const t = r.data as { ok?: boolean; why?: string; limit?: number } | null;
  if (!r.ok || !t) return reply(500, { error: "Could not check today's AI use. Try again in a moment." });
  if (t.ok) return null;
  if (t.why === "team") return reply(429, { error: `Your team has used today's ${TEAM_DAILY_LIMIT} AI requests. Try again tomorrow.` });
  return reply(429, {
    error: t.limit === 0 ? "Your team leader has turned the AI helper off for you. Ask them in Settings."
      : `You have used your ${t.limit} AI requests for today. Your team leader can give you more in Settings.`,
  });
}

// Count one request for a team from before members. Returns the team's count today, or null if it could not be counted.
async function countCall(team: string): Promise<number | null> {
  const r = await rpc("casebook_ai_tick", { p_team: team });
  const n = (r.data as { team?: number } | null)?.team;
  return r.ok && typeof n === "number" ? n : null;
}

// Settings: see, add or remove the team's key. The key is never sent back, only its last 4 characters.
// Everyone sees whether there is one; only the team leader adds, replaces or removes it.
async function manageKey(task: string, team: string, member: Member | null, body: Payload): Promise<Response> {
  if (task === "key_info") {
    const r = await rpc("casebook_key_info", { p_team: team });
    return r.ok ? reply(200, { info: r.data }) : reply(500, { error: "Could not check the team's key. Try again." });
  }
  if (member && !member.leader) {
    return reply(403, { error: "Only your team leader can change the team's OpenAI key." });
  }
  if (task === "key_clear") {
    const r = await rpc("casebook_key_clear", { p_team: team });
    return r.ok ? reply(200, { info: null }) : reply(500, { error: "Could not remove the key. Try again." });
  }
  const key = String(body.key ?? "").trim();
  if (!/^sk-\S{17,397}$/.test(key)) {
    return reply(400, { error: "That does not look like an OpenAI API key. It starts with sk-." });
  }
  const stop = await takeCall(team, member, false);   // counted, so the function cannot be used to try out many keys
  if (stop) return stop;
  const check = await fetch("https://api.openai.com/v1/models", { headers: { Authorization: `Bearer ${key}` } });
  if (check.status === 401) {
    return reply(400, { error: "OpenAI did not accept this key. Copy it again from platform.openai.com." });
  }
  if (!check.ok && check.status !== 403) {   // 403: a key limited to some uses; it may still answer
    return reply(502, { error: "Could not check the key with OpenAI. Try again in a moment." });
  }
  const saved = await rpc("casebook_key_set", { p_team: team, p_key: key, p_by: clip(body.by, 40) });
  return saved.ok ? reply(200, { info: saved.data }) : reply(500, { error: "Could not save the key. Try again." });
}

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return reply(405, { error: "Use POST." });

  const caller = await whoIsAsking(req);
  if (caller instanceof Response) return caller;
  const { team, member } = caller;

  let body: Payload;
  try {
    body = await req.json();
  } catch {
    return reply(400, { error: "The request was not readable." });
  }
  const task = String(body?.task);
  if (task === "key_info" || task === "key_set" || task === "key_clear") return await manageKey(task, team, member, body);
  const makePrompt = TASKS[task];
  if (!makePrompt) return reply(400, { error: "Unknown task." });

  const stored = await rpc("casebook_key_get", { p_team: team });
  if (!stored.ok) return reply(500, { error: "Could not read the team's key. Try again in a moment." });
  const key = typeof stored.data === "string" ? stored.data : "";
  if (!key) {
    const who = member && !member.leader ? "Ask your team leader to add one" : "Add one";
    return reply(412, { error: `Your team has no OpenAI API key yet. ${who} in Settings.`, need_key: true });
  }

  const stop = await takeCall(team, member);
  if (stop) return stop;

  const ai = await fetch("https://api.openai.com/v1/chat/completions", {
    method: "POST",
    headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      model: MODEL,
      reasoning_effort: task === "alternatives" ? "medium" : "low",   // finding exact quotes needs more care
      response_format: { type: "json_object" },
      max_completion_tokens: 8000,
      messages: [{ role: "system", content: VOICE }, { role: "user", content: makePrompt(body) }],
    }),
  });
  if (!ai.ok) {
    console.error("OpenAI", ai.status, (await ai.text()).slice(0, 500));
    const error = ai.status === 401 ? "OpenAI refused your team's key. Replace it in Settings."
      : ai.status === 429 ? "OpenAI is busy or the account is out of credit. Try again in a minute."
      : "The AI helper could not answer. Try again.";
    return reply(502, { error });
  }
  const data = await ai.json();
  try {
    return reply(200, { result: JSON.parse(data?.choices?.[0]?.message?.content ?? "") });
  } catch {
    return reply(502, { error: "The AI answer was not readable. Try again." });
  }
});
