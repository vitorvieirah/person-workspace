export interface RequestOptions extends Omit<RequestInit, 'body' | 'headers'> {
  body?: unknown;
  headers?: Record<string, string>;
}

export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  environment: string;
  timestamp: string;
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api';
const FINANCIAL_ROOT = `${API_BASE_URL}/v1/financial`;

async function parseResponse<T>(response: Response): Promise<T> {
  let payload: unknown = null;
  const text = await response.text();
  try {
    payload = text ? JSON.parse(text) : null;
  } catch {
    payload = text;
  }

  if (!response.ok) {
    const detail =
      payload && typeof payload === 'object' && 'detail' in payload
        ? (payload as { detail: unknown }).detail
        : payload;
    const message =
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail
              .map((x: unknown) =>
                x && typeof x === 'object' && 'msg' in x
                  ? (x as { msg: string }).msg
                  : String(x),
              )
              .join('; ')
          : `Erro HTTP ${response.status}`;
    throw new Error(message);
  }

  return payload as T;
}

async function requestGeneral<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
  const { body, headers, ...rest } = options;
  const url = `${API_BASE_URL}${endpoint}`;
  const response = await fetch(url, {
    ...rest,
    headers: {
      'Content-Type': 'application/json',
      ...headers,
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  return parseResponse<T>(response);
}

async function requestFinancial<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
  const { body, headers, ...rest } = options;
  const url = `${FINANCIAL_ROOT}${endpoint}`;
  const response = await fetch(url, {
    ...rest,
    headers: {
      'Content-Type': 'application/json',
      ...headers,
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  return parseResponse<T>(response);
}

export const http = {
  general: requestGeneral,
  financial: requestFinancial,
  baseUrl: API_BASE_URL,
  financialRoot: FINANCIAL_ROOT,
};
