import type {
  CheckRequest,
  CheckResponse,
  HealthResponse,
  ReviewRequest,
  ReviewResponse,
  ValidationDetail,
} from '../types/api';

const DEFAULT_BASE_URL = 'http://127.0.0.1:8000';

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL;
  if (!configured || typeof configured !== 'string') {
    return DEFAULT_BASE_URL;
  }
  return configured.replace(/\/+$/, '');
}

export class ApiError extends Error {
  status: number;
  isOffline: boolean;
  details: ValidationDetail[] | null;

  constructor(
    message: string,
    options: { status?: number; isOffline?: boolean; details?: ValidationDetail[] | null } = {}
  ) {
    super(message);
    this.name = 'ApiError';
    this.status = options.status ?? 0;
    this.isOffline = options.isOffline ?? false;
    this.details = options.details ?? null;
  }
}

async function requestJson<T>(
  path: string,
  init: RequestInit = {},
  timeoutMs = 15_000
): Promise<T> {
  const baseUrl = getApiBaseUrl();
  const url = `${baseUrl}${path}`;
  const controller = new AbortController();
  const timer = globalThis.setTimeout(() => controller.abort(), timeoutMs);

  // Chain optional external AbortSignal
  if (init.signal) {
    if (init.signal.aborted) {
      controller.abort();
    } else {
      init.signal.addEventListener('abort', () => controller.abort(), { once: true });
    }
  }

  try {
    const response = await fetch(url, {
      ...init,
      signal: controller.signal,
      headers: {
        ...(init.body ? { 'Content-Type': 'application/json' } : {}),
        ...(init.headers ?? {}),
      },
    });

    if (!response.ok) {
      let details: ValidationDetail[] | null = null;
      let message = `API request failed (${response.status})`;
      try {
        const errBody = await response.json();
        if (response.status === 422 && Array.isArray(errBody?.detail)) {
          details = errBody.detail as ValidationDetail[];
          const first = details[0];
          message = first
            ? `Validation error at ${first.loc.join('.')}: ${first.msg}`
            : 'Request validation failed (422).';
        } else if (typeof errBody?.detail === 'string') {
          message = errBody.detail;
        }
      } catch {
        // Keep safe generic status error — never log/echo raw client content
      }
      throw new ApiError(message, { status: response.status, details });
    }

    return (await response.json()) as T;
  } catch (err) {
    if (err instanceof ApiError) {
      throw err;
    }
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiError('Request timed out or was cancelled.', { isOffline: !init.signal?.aborted });
    }
    throw new ApiError(
      CONNECTION_ERROR,
      { isOffline: true }
    );
  } finally {
    globalThis.clearTimeout(timer);
  }
}

export async function fetchHealth(signal?: AbortSignal, timeout = 4000): Promise<HealthResponse> {
  return requestJson<HealthResponse>('/health', { method: 'GET', cache: 'no-store', signal }, timeout);
}

export async function postReview(
  payload: ReviewRequest,
  signal?: AbortSignal
): Promise<ReviewResponse> {
  const timeoutMs = payload.mode === 'full' ? 20_000 : 10_000;
  return requestJson<ReviewResponse>(
    '/review',
    {
      method: 'POST',
      body: JSON.stringify(payload),
      headers: { 'X-Request-Id': payload.request_id },
      signal,
    },
    timeoutMs
  );
}

export async function postCheck(
  payload: CheckRequest,
  signal?: AbortSignal
): Promise<CheckResponse> {
  return requestJson<CheckResponse>(
    '/check',
    {
      method: 'POST',
      body: JSON.stringify(payload),
      headers: { 'X-Request-Id': payload.request_id },
      signal,
    },
    8_000
  );
}

// Cold starts can return a gateway error, HTML with HTTP 200, or a timeout.
export const CONNECTION_ERROR = 'The review service is unavailable. Your text is still here. Check your connection and try again.';

export function transient(error: unknown): boolean {
  return error instanceof ApiError &&
    (error.isOffline || [408, 502, 503, 504].includes(error.status));
}

export async function waitForHealth(): Promise<HealthResponse> {
  const deadline = Date.now() + 90_000;
  let delay = 1000;
  while (Date.now() < deadline) {
    try {
      const health = await fetchHealth(undefined, Math.min(5000, deadline - Date.now()));
      if (health?.status === 'ok' && health.rules_ready === true) return health;
    } catch (error) {
      if (!transient(error)) throw error;
    }
    await new Promise(resolve => setTimeout(resolve, Math.min(delay, Math.max(0, deadline - Date.now()))));
    delay = Math.min(delay * 2, 8000);
  }
  throw new ApiError(CONNECTION_ERROR, { isOffline: true });
}
