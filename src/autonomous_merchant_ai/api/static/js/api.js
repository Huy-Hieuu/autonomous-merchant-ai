// The HTTP API, as the console uses it.

export class ApiError extends Error {}

async function request(path, init) {
  let response;
  try {
    response = await fetch(path, init);
  } catch {
    throw new ApiError("Cannot reach the server. Is it still running?");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : `HTTP ${response.status}`;
    throw new ApiError(detail);
  }
  return response;
}

const getJSON = async (path) => (await request(path)).json();

function post(path, body, signal) {
  return request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
}

let metaPromise = null;

/** Shop, model routes and tools. Loaded once; a failed load is retried on the next call. */
export function loadMeta() {
  metaPromise ??= getJSON("/v1/meta").catch((error) => {
    metaPromise = null;
    throw error;
  });
  return metaPromise;
}

export const loadUsage = () => getJSON("/v1/usage");
export const loadDrafts = () => getJSON("/v1/drafts");

/** Run one tool directly. Returns `{ data, error }`: parsed JSON, or the tool's error text. */
export async function runTool(name, args = {}) {
  const reply = await (await post(`/v1/tools/${encodeURIComponent(name)}`, { arguments: args })).json();
  return parseToolContent(reply.content, reply.is_error);
}

export function parseToolContent(content, isError) {
  if (isError) return { data: null, error: content.replace(/^Error:\s*/, "") };
  try {
    return { data: JSON.parse(content), error: null };
  } catch {
    return { data: content, error: null };
  }
}

/** One agent turn as an async stream of events. The first event is `{type: "request", id}`. */
export async function* streamChat(message, conversationId, signal) {
  const response = await post("/v1/chat/stream", { message, conversation_id: conversationId }, signal);
  yield { type: "request", id: response.headers.get("x-request-id") };
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) return;
    buffer += value;
    let end;
    while ((end = buffer.indexOf("\n\n")) >= 0) {
      const data = buffer.slice(0, end).split("\n").find((line) => line.startsWith("data: "));
      buffer = buffer.slice(end + 2);
      if (data) yield JSON.parse(data.slice(6));
    }
  }
}
