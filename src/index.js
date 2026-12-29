import { AccountingError, assertBalanced } from './ledger.js';

const TELEGRAM_SECRET_HEADER = 'X-Telegram-Bot-Api-Secret-Token';
const GITHUB_API = 'https://api.github.com';
const INTENTS = new Set(['accounting', 'report', 'code', 'general']);

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);

    try {
      if (request.method === 'GET' && pathname === '/health') {
        return json({ ok: true, service: 'khaliha' });
      }
      if (request.method === 'POST' && pathname === '/telegram/webhook') {
        return await handleTelegramUpdate(request, env);
      }
      if (request.method === 'POST' && pathname === '/journal/validate') {
        return await handleJournalValidation(request, env);
      }
      return json({ error: 'not_found' }, 404);
    } catch (error) {
      console.error('unhandled_worker_error', { message: error.message });
      return json({ error: 'internal_error' }, 500);
    }
  },
};

function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json; charset=utf-8' },
  });
}

async function handleTelegramUpdate(request, env) {
  const provided = request.headers.get(TELEGRAM_SECRET_HEADER);
  if (!env.TELEGRAM_WEBHOOK_SECRET || provided !== env.TELEGRAM_WEBHOOK_SECRET) {
    return json({ error: 'unauthorized' }, 401);
  }

  const update = await request.json();
  const message = update.message ?? update.edited_message;
  if (!message?.text) return json({ ok: true, ignored: 'unsupported_update' });
  if (message.from?.is_bot) return json({ ok: true, ignored: 'bot_sender' });

  const intent = await classifyIntent(env, message.text);
  const dispatched = await dispatchToGitHub(env, {
    update_id: update.update_id,
    chat_id: message.chat?.id,
    user_id: message.from?.id,
    text: message.text.slice(0, 2000),
    intent: intent.label,
  });

  return json({ ok: true, intent: intent.label, dispatched });
}

async function classifyIntent(env, text) {
  const fallback = { label: 'general', model: 'fallback' };
  if (!env.AI?.run) return fallback;

  try {
    const response = await env.AI.run('@cf/meta/llama-3.1-8b-instruct', {
      messages: [
        {
          role: 'system',
          content:
            'Classify the user request. Answer with one word only: accounting, report, code, or general.',
        },
        { role: 'user', content: text.slice(0, 1000) },
      ],
      max_tokens: 8,
    });
    const label = String(response?.response ?? '')
      .trim()
      .toLowerCase()
      .replace(/[^a-z]/g, '');
    return { label: INTENTS.has(label) ? label : 'general', model: 'workers-ai' };
  } catch (error) {
    console.error('intent_classification_failed', { message: error.message });
    return fallback;
  }
}

async function dispatchToGitHub(env, payload) {
  if (!env.GITHUB_DISPATCH_TOKEN || !env.GITHUB_REPO) return false;

  const response = await fetch(`${GITHUB_API}/repos/${env.GITHUB_REPO}/dispatches`, {
    method: 'POST',
    headers: {
      authorization: `Bearer ${env.GITHUB_DISPATCH_TOKEN}`,
      accept: 'application/vnd.github+json',
      'content-type': 'application/json',
      'user-agent': 'khaliha-worker',
    },
    body: JSON.stringify({ event_type: 'telegram_update', client_payload: payload }),
  });

  if (!response.ok) {
    console.error('github_dispatch_failed', { status: response.status });
    return false;
  }
  return true;
}

async function handleJournalValidation(request, env) {
  const provided = request.headers.get('X-Internal-Token');
  if (!env.INTERNAL_API_TOKEN || provided !== env.INTERNAL_API_TOKEN) {
    return json({ error: 'unauthorized' }, 401);
  }

  const body = await request.json();
  try {
    const result = assertBalanced(body.entries);
    return json({ balanced: true, debits: result.debits, credits: result.credits });
  } catch (error) {
    if (error instanceof AccountingError) {
      return json({ balanced: false, error: error.message }, 422);
    }
    throw error;
  }
}
