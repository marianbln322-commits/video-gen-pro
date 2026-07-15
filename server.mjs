import { createServer } from 'node:http';
import { randomBytes } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { GoogleGenAI } from '@google/genai';

const ROOT = dirname(fileURLToPath(import.meta.url));
const APP_FILE = join(ROOT, 'longform-studio-v2.html');
const PORT = Number(process.env.PORT || 3000);
const MAX_REQUEST_BYTES = 80 * 1024 * 1024;
const TEXT_MODELS = new Set(['gemini-2.5-flash']);
const IMAGE_MODELS = new Set([
  'gemini-3.1-flash-image',
  'gemini-3.1-flash-lite-image',
  'gemini-3-pro-image',
]);
const TTS_MODELS = new Set(['gemini-3.1-flash-tts-preview']);
const VOICES = new Set([
  'Zephyr', 'Puck', 'Charon', 'Kore', 'Fenrir', 'Leda', 'Orus', 'Aoede',
  'Callirrhoe', 'Autonoe', 'Enceladus', 'Iapetus', 'Umbriel', 'Algieba',
  'Despina', 'Erinome', 'Algenib', 'Rasalgethi', 'Laomedeia', 'Achernar',
  'Alnilam', 'Schedar', 'Gacrux', 'Pulcherrima', 'Achird', 'Zubenelgenubi',
  'Vindemiatrix', 'Sadachbia', 'Sadaltager', 'Sulafat',
]);
const SESSION_COOKIE = 'longform_session';
const SESSION_TTL_MS = 12 * 60 * 60 * 1000;
const RATE_WINDOW_MS = 60 * 60 * 1000;
const RATE_LIMIT = 3600;
const sessions = new Map();
const ipBudgets = new Map();

class HttpError extends Error {
  constructor(message, status = 500) {
    super(message);
    this.status = status;
  }
}

function sendJson(res, status, body) {
  const data = JSON.stringify(body);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(data),
    'Cache-Control': 'no-store',
    'X-Content-Type-Options': 'nosniff',
  });
  res.end(data);
}

async function readJson(req) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > MAX_REQUEST_BYTES) throw new HttpError('Cererea media este prea mare', 413);
    chunks.push(chunk);
  }
  try {
    return JSON.parse(Buffer.concat(chunks).toString('utf8') || '{}');
  } catch {
    throw new HttpError('JSON invalid', 400);
  }
}

function cookieValue(req, name) {
  const cookies = String(req.headers.cookie || '').split(';');
  for (const cookie of cookies) {
    const [key, ...rest] = cookie.trim().split('=');
    if (key === name) return decodeURIComponent(rest.join('='));
  }
  return '';
}

function clientIp(req) {
  return req.socket.remoteAddress || 'unknown';
}

function issueSession(req, res) {
  const now = Date.now();
  for (const [id, session] of sessions) if (session.expiresAt <= now) sessions.delete(id);
  let id = cookieValue(req, SESSION_COOKIE);
  let session = sessions.get(id);
  if (!session || session.expiresAt <= now) {
    id = randomBytes(32).toString('base64url');
    session = { expiresAt: now + SESSION_TTL_MS, windowStartedAt: now, points: 0, active: 0 };
    sessions.set(id, session);
  } else {
    session.expiresAt = now + SESSION_TTL_MS;
  }
  const secure = String(req.headers['x-forwarded-proto'] || '').split(',')[0].trim() === 'https' || req.socket.encrypted;
  res.setHeader('Set-Cookie', `${SESSION_COOKIE}=${encodeURIComponent(id)}; Path=/; HttpOnly; SameSite=Strict; Max-Age=${Math.floor(SESSION_TTL_MS / 1000)}${secure ? '; Secure' : ''}`);
  return id;
}

function spendBudget(record, cost, now) {
  if (now - record.windowStartedAt >= RATE_WINDOW_MS) {
    record.windowStartedAt = now;
    record.points = 0;
  }
  if (record.points + cost > RATE_LIMIT) throw new HttpError('Limita de generare a sesiunii a fost atinsă; încearcă din nou mai târziu', 429);
  record.points += cost;
}

function authorizeGemini(req, cost) {
  const expectedHost = String(req.headers['x-forwarded-host'] || req.headers.host || '').split(',')[0].trim();
  const origin = String(req.headers.origin || '').trim();
  let originHost = '';
  try { originHost = new URL(origin).host; } catch {}
  if (!originHost || originHost !== expectedHost || (req.headers['sec-fetch-site'] && req.headers['sec-fetch-site'] !== 'same-origin')) {
    throw new HttpError('Cerere Gemini respinsă: este permisă numai interfața same-origin', 403);
  }
  const id = cookieValue(req, SESSION_COOKIE);
  const session = sessions.get(id);
  const now = Date.now();
  if (!session || session.expiresAt <= now) throw new HttpError('Sesiune expirată; reîncarcă aplicația', 401);
  if (session.active >= 4) throw new HttpError('Prea multe generări simultane în această sesiune', 429);
  let ipBudget = ipBudgets.get(clientIp(req));
  if (!ipBudget || now - ipBudget.windowStartedAt >= RATE_WINDOW_MS) {
    ipBudget = { windowStartedAt: now, points: 0 };
    ipBudgets.set(clientIp(req), ipBudget);
  }
  spendBudget(session, cost, now);
  spendBudget(ipBudget, cost, now);
  session.active += 1;
  session.expiresAt = now + SESSION_TTL_MS;
  return () => { session.active = Math.max(0, session.active - 1); };
}

function getApiKey() {
  const key = String(process.env.GEMINI_API_KEY || '').trim();
  if (!key) {
    throw new HttpError(
      'Runtime-ul nu are secretul GEMINI_API_KEY. Deschide proiectul în Google AI Studio Build mode pentru configurarea automată.',
      503,
    );
  }
  return key;
}

function getClient() {
  return new GoogleGenAI({ apiKey: getApiKey() });
}

function requestAbortContext(req, res) {
  const controller = new AbortController();
  const abort = () => {
    if (!res.writableEnded) controller.abort();
  };
  req.once('aborted', abort);
  res.once('close', abort);
  return {
    signal: controller.signal,
    cleanup() {
      req.off('aborted', abort);
      res.off('close', abort);
    },
  };
}

function requireModel(value, allowed, kind) {
  const model = String(value || '').trim();
  if (!allowed.has(model)) throw new HttpError(`Model ${kind} nepermis: ${model || 'nespecificat'}`, 400);
  return model;
}

function mediaBlock(value, kind) {
  const direct = value?.[`output_${kind}`] || value?.[`output${kind[0].toUpperCase()}${kind.slice(1)}`];
  if (direct?.data) return direct;
  const queue = [value];
  while (queue.length) {
    const current = queue.shift();
    if (!current || typeof current !== 'object') continue;
    if (typeof current.data === 'string' && current.data.length > 100 &&
        (!current.type || String(current.type).includes(kind))) return current;
    for (const child of Object.values(current)) {
      if (child && typeof child === 'object') queue.push(...(Array.isArray(child) ? child : [child]));
    }
  }
  return null;
}

async function generateContent(body, req, res) {
  const model = requireModel(body.model, TEXT_MODELS, 'text/transcriere');
  const payload = body.payload;
  if (!payload || typeof payload !== 'object') throw new HttpError('Payload Gemini lipsă', 400);
  const request = requestAbortContext(req, res);
  try {
    const response = await fetch(
      `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'x-goog-api-key': getApiKey(),
        },
        body: JSON.stringify(payload),
        signal: request.signal,
      },
    );
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new HttpError(result?.error?.message || `Gemini HTTP ${response.status}`, response.status);
    return result;
  } finally {
    request.cleanup();
  }
}

async function generateImage(body, req, res) {
  const model = requireModel(body.model, IMAGE_MODELS, 'imagine');
  const prompt = String(body.prompt || '').trim();
  const aspectRatio = ['16:9', '9:16', '1:1'].includes(body.aspectRatio) ? body.aspectRatio : '16:9';
  if (!prompt) throw new HttpError('Promptul imaginii este gol', 400);
  const request = requestAbortContext(req, res);
  try {
    const interaction = await getClient().interactions.create({
      model,
      input: prompt,
      response_format: {
        type: 'image',
        mime_type: 'image/jpeg',
        aspect_ratio: aspectRatio,
        image_size: '2K',
      },
    }, { signal: request.signal });
    const image = mediaBlock(interaction, 'image');
    if (!image?.data) throw new HttpError('Nano Banana nu a returnat o imagine', 502);
    return {
      data: image.data,
      mime: image.mime_type || image.mimeType || 'image/jpeg',
    };
  } finally {
    request.cleanup();
  }
}

async function generateSpeech(body, req, res) {
  const model = requireModel(body.model, TTS_MODELS, 'TTS');
  const voice = String(body.voice || '').trim();
  const text = String(body.text || '').trim();
  const direction = String(body.direction || '').trim();
  if (!VOICES.has(voice)) throw new HttpError('Voce Gemini invalidă', 400);
  if (!text) throw new HttpError('Textul TTS este gol', 400);
  const input = [
    'Audio Profile:', direction || 'Narator român clar, natural și consecvent.',
    'Scene: studio vocal profesional, fără muzică sau efecte sonore.',
    'Director’s Notes: recită fidel, nu adăuga și nu omite cuvinte; pronunță natural cifrele, numele și acronimele.',
    '',
    'Transcript:',
    text,
  ].join('\n');
  const request = requestAbortContext(req, res);
  try {
    const interaction = await getClient().interactions.create({
      model,
      input,
      response_format: { type: 'audio' },
      generation_config: {
        speech_config: [{ voice }],
      },
    }, { signal: request.signal });
    const audio = mediaBlock(interaction, 'audio');
    if (!audio?.data) throw new HttpError('Gemini TTS nu a returnat audio', 502);
    return {
      data: audio.data,
      mime: audio.mime_type || audio.mimeType || 'audio/L16;rate=24000',
    };
  } finally {
    request.cleanup();
  }
}

async function route(req, res) {
  const url = new URL(req.url || '/', `http://${req.headers.host || 'localhost'}`);
  if (req.method === 'GET' && url.pathname === '/api/health') {
    return sendJson(res, 200, {
      ok: true,
      runtime: 'server-side',
      geminiConfigured: Boolean(String(process.env.GEMINI_API_KEY || '').trim()),
      models: {
        text: [...TEXT_MODELS],
        image: [...IMAGE_MODELS],
        tts: [...TTS_MODELS],
      },
    });
  }
  if (req.method === 'POST' && url.pathname === '/api/gemini/generate-content') {
    const release = authorizeGemini(req, 2);
    try { return sendJson(res, 200, await generateContent(await readJson(req), req, res)); }
    finally { release(); }
  }
  if (req.method === 'POST' && url.pathname === '/api/gemini/image') {
    const release = authorizeGemini(req, 5);
    try { return sendJson(res, 200, await generateImage(await readJson(req), req, res)); }
    finally { release(); }
  }
  if (req.method === 'POST' && url.pathname === '/api/gemini/tts') {
    const release = authorizeGemini(req, 3);
    try { return sendJson(res, 200, await generateSpeech(await readJson(req), req, res)); }
    finally { release(); }
  }
  if (req.method === 'GET' && (url.pathname === '/' || url.pathname === '/longform-studio-v2.html')) {
    issueSession(req, res);
    const html = await readFile(APP_FILE);
    res.writeHead(200, {
      'Content-Type': 'text/html; charset=utf-8',
      'Content-Length': html.length,
      'Cache-Control': 'no-cache',
      'X-Content-Type-Options': 'nosniff',
      'Referrer-Policy': 'same-origin',
    });
    return res.end(html);
  }
  sendJson(res, 404, { error: 'Ruta nu există' });
}

const server = createServer(async (req, res) => {
  try {
    await route(req, res);
  } catch (error) {
    const status = Number(error?.status) || (error?.name === 'AbortError' ? 499 : 500);
    if (!res.headersSent) sendJson(res, status, { error: error?.message || 'Eroare internă' });
    else res.destroy();
  }
});

server.listen(PORT, '0.0.0.0', () => {
  console.log(`Longform Agent rulează pe http://0.0.0.0:${PORT}`);
});
