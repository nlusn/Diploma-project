// Typed client for the EquipScan backend. The shapes follow the API contract in backend/README.md.
import Constants from 'expo-constants';
import { File } from 'expo-file-system';

export type MachineCard = {
  id: number;
  name: string;
  class_label: string;
  reference_photo: string | null;
  muscles: { primary: string[]; secondary: string[] };
  setup: string[];
  technique: string[];
  safety: string[];
  sets_and_reps: { sets: [number, number]; reps: [number, number] } | null;
  duration_minutes: [number, number] | null;
  media: { type: 'image' | 'animation' | 'video'; path: string; licence: string }[];
  sources: string[];
  notice: string;
};

export type MachineSummary = Pick<MachineCard, 'id' | 'name' | 'class_label' | 'reference_photo'>;

export type RecognizeResult =
  | { status: 'recognized'; confidence: number; elapsed_ms: number; machine: MachineCard }
  | {
      status: 'unknown';
      confidence: number;
      elapsed_ms: number;
      top_guess: string;
      reason: 'low_confidence' | 'no_guidance_entry';
    };

// FR12: the app shows its own message for each of these
export type ApiErrorKind = 'connection' | 'invalid' | 'large' | 'server';

export class ApiError extends Error {
  constructor(public kind: ApiErrorKind, message: string) {
    super(message);
  }
}

const BACKEND_PORT = 8000;
const TIMEOUT_MS = 20000;

/**
 * The backend address. EXPO_PUBLIC_API_URL wins; otherwise, in development, the backend is assumed to run on the
 * same computer as the Expo dev server, whose address the app already knows (Constants.expoConfig.hostUri).
 */
export function defaultApiUrl(): string {
  const fromEnv = process.env.EXPO_PUBLIC_API_URL;
  if (fromEnv) return fromEnv.replace(/\/+$/, '');
  const host = Constants.expoConfig?.hostUri?.split(':')[0];
  // with --tunnel the dev server host is a public tunnel name, which does not lead to the backend
  if (host && /^[\d.]+$|^localhost$/.test(host)) return `http://${host}:${BACKEND_PORT}`;
  return '';
}

async function request(url: string, init?: RequestInit): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } catch (e) {
    // keep the original error text: the error sheet shows it, which makes problems on a phone easy to report
    throw new ApiError('connection', controller.signal.aborted ? 'Timed out after 20 s' : String(e));
  } finally {
    clearTimeout(timer);
  }
}

/**
 * Build the multipart body by hand. Since SDK 58 the global fetch is expo/fetch, which cannot send React Native's
 * `{ uri, name, type }` form parts: it throws before any request leaves the phone.
 */
async function photoForm(photo: { uri: string; mimeType?: string }) {
  const type = photo.mimeType === 'image/png' ? 'image/png' : 'image/jpeg';
  let bytes: Uint8Array;
  try {
    bytes = new Uint8Array(await new File(photo.uri).arrayBuffer());
  } catch (e) {
    throw new ApiError('invalid', `Photo cannot be read: ${String(e)}`);
  }
  const boundary = `equipscan${Date.now().toString(16)}${Math.random().toString(16).slice(2)}`;
  const head = new TextEncoder().encode(
    `--${boundary}\r\nContent-Disposition: form-data; name="photo"; filename="photo.${type === 'image/png' ? 'png' : 'jpg'}"\r\n` +
      `Content-Type: ${type}\r\n\r\n`,
  );
  const tail = new TextEncoder().encode(`\r\n--${boundary}--\r\n`);
  const body = new Uint8Array(head.length + bytes.length + tail.length);
  body.set(head, 0);
  body.set(bytes, head.length);
  body.set(tail, head.length + bytes.length);
  return { body, contentType: `multipart/form-data; boundary=${boundary}` };
}

export async function recognize(baseUrl: string, photo: { uri: string; mimeType?: string }): Promise<RecognizeResult> {
  const { body, contentType } = await photoForm(photo);
  const res = await request(`${baseUrl}/recognize`, {
    method: 'POST',
    headers: { 'Content-Type': contentType },
    body,
  });
  if (res.status === 413) throw new ApiError('large', 'Photo is too large');
  if (res.status === 400 || res.status === 415 || res.status === 422) throw new ApiError('invalid', 'Photo cannot be read');
  if (!res.ok) throw new ApiError('server', `Server error ${res.status}`);
  return (await res.json()) as RecognizeResult;
}

export async function listMachines(baseUrl: string): Promise<MachineSummary[]> {
  const res = await request(`${baseUrl}/machines`);
  if (!res.ok) throw new ApiError('server', `Server error ${res.status}`);
  return (await res.json()) as MachineSummary[];
}

export async function getMachine(baseUrl: string, classLabel: string): Promise<MachineCard> {
  const res = await request(`${baseUrl}/machines/${encodeURIComponent(classLabel)}`);
  if (!res.ok) throw new ApiError('server', `Server error ${res.status}`);
  return (await res.json()) as MachineCard;
}

export async function checkServer(baseUrl: string): Promise<{ model: string; machines: number }> {
  const res = await request(`${baseUrl}/health`);
  if (!res.ok) throw new ApiError('server', `Server error ${res.status}`);
  return (await res.json()) as { model: string; machines: number };
}
