// The Casebook's AI helper, run by Supabase as an Edge Function.
// It holds the OpenAI key, so the key never reaches the web page. The page sends a task name and
// the text that task needs; the instructions to the model live here, so the function cannot be
// used as a general chatbot. Only teams can use it, and each team has a daily limit.
import "jsr:@supabase/functions-js/edge-runtime.d.ts";

const MODEL = "gpt-6-luna";
const TEAM_DAILY_LIMIT = 300;   // requests per team per day
const ALL_DAILY_LIMIT = 3000;   // requests per day for everyone together
const TEAM_CODE = /^[a-z0-9_-]{6,40}$/;

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "apikey, authorization, content-type, x-casebook-team, x-client-info",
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
The team selected these words: "${clip(p.selected, 1500)}"
What the team is not satisfied with: "${clip(p.complaint, 800) || "They did not say. Make it stronger and clearer."}"

Write 3 different replacements for the selected words only. Each must read naturally in place of the selected words, keep the same ethical framework unless the team's complaint asks for a different one, and take a different approach from the other two.
Return {"options": [{"text": the replacement words, "why": one short sentence on what this option does differently}]}.`,
};

async function countCall(team: string): Promise<{ team: number; all: number } | null> {
  const url = Deno.env.get("SUPABASE_URL");
  const service = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
  if (!url || !service) return null;
  const r = await fetch(`${url}/rest/v1/rpc/casebook_ai_tick`, {
    method: "POST",
    headers: { apikey: service, Authorization: `Bearer ${service}`, "Content-Type": "application/json" },
    body: JSON.stringify({ p_team: team }),
  });
  return r.ok ? await r.json() : null;
}

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return reply(405, { error: "Use POST." });

  const team = req.headers.get("x-casebook-team") ?? "";
  if (!TEAM_CODE.test(team)) return reply(403, { error: "Join a team (the dot at the top of the page) to use the AI helper." });

  let body: Payload;
  try {
    body = await req.json();
  } catch {
    return reply(400, { error: "The request was not readable." });
  }
  const makePrompt = TASKS[String(body?.task)];
  if (!makePrompt) return reply(400, { error: "Unknown task." });

  const key = Deno.env.get("OPENAI_API_KEY");
  if (!key) return reply(503, { error: "The AI helper is not set up yet: add OPENAI_API_KEY in Supabase, Edge Functions, Secrets." });

  const used = await countCall(team);
  if (!used) return reply(500, { error: "Could not check today's AI use. Try again in a moment." });
  if (used.team > TEAM_DAILY_LIMIT) return reply(429, { error: `Your team has used today's ${TEAM_DAILY_LIMIT} AI requests. Try again tomorrow.` });
  if (used.all > ALL_DAILY_LIMIT) return reply(429, { error: "The AI helper has reached today's limit. Try again tomorrow." });

  const ai = await fetch("https://api.openai.com/v1/chat/completions", {
    method: "POST",
    headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      model: MODEL,
      reasoning_effort: "low",
      response_format: { type: "json_object" },
      max_completion_tokens: 4000,
      messages: [{ role: "system", content: VOICE }, { role: "user", content: makePrompt(body) }],
    }),
  });
  if (!ai.ok) {
    console.error("OpenAI", ai.status, (await ai.text()).slice(0, 500));
    const error = ai.status === 401 ? "OpenAI refused the key. Check OPENAI_API_KEY in Supabase."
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
