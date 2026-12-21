// Free-tier LLM providers, tried in this order. All speak the OpenAI chat
// completions format. A provider without its key is skipped; 429, 5xx, timeout
// or any other failure moves to the next. One key per provider.
// Model ids change often: override with <NAME>_MODEL (e.g. GROQ_MODEL).
// Files starting with "_" are not deployed as routes by Vercel.
export const PROVIDERS = [
  { name: 'groq', key: 'GROQ_API_KEY', url: 'https://api.groq.com/openai/v1/chat/completions',
    models: ['openai/gpt-oss-120b', 'openai/gpt-oss-20b'], extra: { reasoning_effort: 'low' } },
  { name: 'gemini', key: 'GEMINI_API_KEY', url: 'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions',
    models: ['gemini-flash-latest'] },
  { name: 'cerebras', key: 'CEREBRAS_API_KEY', url: 'https://api.cerebras.ai/v1/chat/completions',
    models: ['gpt-oss-120b'] },
  { name: 'mistral', key: 'MISTRAL_API_KEY', url: 'https://api.mistral.ai/v1/chat/completions',
    models: ['mistral-small-latest'] },
  { name: 'openrouter', key: 'OPENROUTER_API_KEY', url: 'https://openrouter.ai/api/v1/chat/completions',
    models: ['openrouter/free'] },
  { name: 'siliconflow', key: 'SILICONFLOW_API_KEY', url: 'https://api.siliconflow.com/v1/chat/completions',
    models: ['Qwen/Qwen2.5-7B-Instruct'] },
];

export function hasProvider(env) {
  return PROVIDERS.some(p => env[p.key]);
}

// Returns {response, provider, model, errors}; response is null if all failed.
// totalMs keeps the Edge function inside its 25 s first-byte limit.
export async function callLLM(messages, { env, fetchImpl = fetch, timeoutMs = 7000, totalMs = 18000 }) {
  const errors = [];
  const deadline = Date.now() + totalMs;
  for (const p of PROVIDERS) {
    const apiKey = env[p.key];
    if (!apiKey) continue;
    const override = env[`${p.name.toUpperCase()}_MODEL`];
    for (const model of override ? [override] : p.models) {
      const left = deadline - Date.now();
      if (left <= 0) return { response: null, errors };
      const ctrl = new AbortController();
      const timer = setTimeout(() => ctrl.abort(), Math.min(timeoutMs, left));
      try {
        const res = await fetchImpl(p.url, {
          method: 'POST',
          headers: { 'Authorization': `Bearer ${apiKey}`, 'Content-Type': 'application/json' },
          body: JSON.stringify({ model, messages, stream: true, temperature: 0.2, max_tokens: 900, ...p.extra }),
          signal: ctrl.signal,
        });
        if (res.ok && res.body) return { response: res, provider: p.name, model, errors };
        errors.push(`${p.name}/${model}: HTTP ${res.status}`);
        if (res.status === 401 || res.status === 403) break; // bad key: skip the provider
      } catch (e) {
        errors.push(`${p.name}/${model}: ${e.name === 'AbortError' ? 'timeout' : 'network error'}`);
      } finally {
        clearTimeout(timer);
      }
    }
  }
  return { response: null, errors };
}
