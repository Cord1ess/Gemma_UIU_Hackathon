const BASE = '/api';

async function json(res) {
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`;
    try {
      const b = await res.json();
      if (b.detail) detail = b.detail;
    } catch {}
    throw new Error(detail);
  }
  return res.json();
}

export async function health() {
  try {
    return await json(await fetch(`${BASE}/health`));
  } catch {
    return { ok: false, ollama: false, txrv: false };
  }
}

/** Streams pipeline stage events, then resolves with the final TriageResult. */
export async function screen({ image, symptoms, record, patient }, onStage) {
  const fd = new FormData();
  fd.append('image', image);
  fd.append('symptoms', JSON.stringify(symptoms));
  fd.append('record', JSON.stringify(record));
  fd.append('patient', JSON.stringify(patient));

  const res = await fetch(`${BASE}/screen`, { method: 'POST', body: fd });
  if (!res.ok || !res.body) return json(res);

  // NDJSON: one event per line. {stage,...} events, then {result:{...}}.
  const reader = res.body.getReader();
  const dec = new TextDecoder();
  let buf = '';
  let result = null;
  let serverError = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    const lines = buf.split('\n');
    buf = lines.pop() ?? '';
    for (const line of lines) {
      if (!line.trim()) continue;
      let evt;
      try {
        evt = JSON.parse(line);
      } catch {
        continue; // a malformed line must not kill the whole run
      }
      if (evt.result) result = evt.result;
      else if (evt.error) serverError = evt.error;
      else onStage?.(evt);
    }
  }
  if (!result) throw new Error(serverError || 'No result returned');
  return result;
}

export const savePatient = (payload) =>
  json(
    fetch(`${BASE}/patients`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(payload)
    }).then((r) => r)
  );

export const listPatients = () => json(fetch(`${BASE}/patients`));
