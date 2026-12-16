// Garuda Teams edge ingest (prototype).
//
// GitHub sends App webhooks here. The Worker checks the HMAC signature before
// anything else, puts the verified delivery on a Queue and answers 202 right
// away. A queue consumer forwards each delivery to the Garuda Teams server,
// which verifies the signature again (its own check stays authoritative),
// and retries with backoff while the server is unavailable.

export interface Env {
  INGEST: Queue<Delivery>;
  GITHUB_WEBHOOK_SECRET: string;
  TEAMS_ORIGIN: string;
}

interface Delivery {
  id: string;
  event: string;
  signature: string;
  body: string;
  receivedAt: string;
}

// The same cap teams-server applies to webhook bodies.
const MAX_BODY = 1 << 20;

export default {
  async fetch(req: Request, env: Env): Promise<Response> {
    const url = new URL(req.url);
    if (url.pathname === "/healthz") return json(200, { status: "ok" });
    if (url.pathname !== "/webhooks/github") return json(404, { error: "not_found" });
    if (req.method !== "POST") return json(405, { error: "method_not_allowed" });

    const event = req.headers.get("X-GitHub-Event") ?? "";
    const id = req.headers.get("X-GitHub-Delivery") ?? "";
    const signature = req.headers.get("X-Hub-Signature-256") ?? "";
    if (!event || !id || !signature) return json(400, { error: "missing_github_headers" });
    if (!env.GITHUB_WEBHOOK_SECRET) return json(503, { error: "not_configured" });

    const raw = await req.arrayBuffer();
    if (raw.byteLength > MAX_BODY) return json(413, { error: "body_too_large" });
    if (!(await verifySignature(env.GITHUB_WEBHOOK_SECRET, raw, signature))) {
      return json(401, { error: "invalid_signature" });
    }

    await env.INGEST.send({
      id,
      event,
      signature,
      body: new TextDecoder().decode(raw),
      receivedAt: new Date().toISOString(),
    });
    return json(202, { queued: id });
  },

  async queue(batch: MessageBatch<Delivery>, env: Env): Promise<void> {
    for (const msg of batch.messages) {
      const d = msg.body;
      try {
        const res = await fetch(`${env.TEAMS_ORIGIN}/webhooks/github`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-GitHub-Event": d.event,
            "X-GitHub-Delivery": d.id,
            "X-Hub-Signature-256": d.signature,
          },
          body: d.body,
        });
        if (res.ok) {
          console.log(JSON.stringify({ forwarded: d.id, event: d.event, status: res.status, attempt: msg.attempts }));
          msg.ack();
        } else if (res.status >= 500 || res.status === 429) {
          console.log(JSON.stringify({ retry: d.id, status: res.status, attempt: msg.attempts }));
          msg.retry({ delaySeconds: Math.min(60, 2 ** msg.attempts) });
        } else {
          // Teams rejected it permanently (for example a bad signature); do not retry.
          console.log(JSON.stringify({ dropped: d.id, status: res.status }));
          msg.ack();
        }
      } catch (err) {
        console.log(JSON.stringify({ retry: d.id, error: String(err), attempt: msg.attempts }));
        msg.retry({ delaySeconds: Math.min(60, 2 ** msg.attempts) });
      }
    }
  },
} satisfies ExportedHandler<Env, Delivery>;

// verifySignature checks GitHub's "sha256=<hex>" header with WebCrypto, which
// compares in constant time.
async function verifySignature(secret: string, body: ArrayBuffer, header: string): Promise<boolean> {
  const m = /^sha256=([0-9a-f]{64})$/.exec(header);
  if (!m) return false;
  const sig = new Uint8Array(32);
  for (let i = 0; i < 32; i++) sig[i] = parseInt(m[1].slice(i * 2, i * 2 + 2), 16);
  const key = await crypto.subtle.importKey(
    "raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["verify"],
  );
  return crypto.subtle.verify("HMAC", key, sig, body);
}

function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}
