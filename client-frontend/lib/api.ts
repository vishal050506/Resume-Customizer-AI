import type {
  AuthTokenResponse,
  CoverLetterResponse,
  CustomizationSection,
  CustomizationTone,
  CustomizedResumeContent,
  CustomizeResumeResponse,
  ExportFormat,
  HealthResponse,
  HistoryDetailResponse,
  HistorySummaryItem,
  UserProfile,
} from "@/types/resume";

const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000"
).replace(/\/+$/, "");

const API_V1_URL = `${API_BASE_URL}/api/v1`;
const AUTH_TOKEN_KEY = "resume_ai_access_token";

export function getStoredAuthToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(AUTH_TOKEN_KEY);
}

export function setStoredAuthToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) {
    window.localStorage.setItem(AUTH_TOKEN_KEY, token);
  } else {
    window.localStorage.removeItem(AUTH_TOKEN_KEY);
  }
}

function authHeaders(extra?: Record<string, string>): Record<string, string> {
  const token = getStoredAuthToken();
  return {
    ...(extra ?? {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

export class ApiClientError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(message: string, status: number, code = "api_error") {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
  }
}

async function parseErrorResponse(response: Response): Promise<ApiClientError> {
  try {
    const data = (await response.json()) as {
      error?: { code?: string; message?: string };
      detail?: string | Array<{ msg?: string }>;
    };

    if (data.error?.message) {
      return new ApiClientError(
        data.error.message,
        response.status,
        data.error.code ?? "api_error"
      );
    }

    if (typeof data.detail === "string") {
      return new ApiClientError(data.detail, response.status, "request_error");
    }

    if (Array.isArray(data.detail) && data.detail.length > 0) {
      const messages = data.detail
        .map((item) => item.msg)
        .filter((msg): msg is string => Boolean(msg));
      if (messages.length > 0) {
        return new ApiClientError(
          messages.join(" "),
          response.status,
          "validation_error"
        );
      }
    }
  } catch {
    // Fallback to HTTP status text when body is not JSON.
  }

  return new ApiClientError(
    `Request failed with status ${response.status}.`,
    response.status
  );
}

async function safeFetch(input: string, init?: RequestInit): Promise<Response> {
  try {
    return await fetch(input, init);
  } catch {
    throw new ApiClientError(
      `Unable to reach the backend server at ${API_BASE_URL}. Make sure FastAPI is running.`,
      0,
      "network_error"
    );
  }
}

export async function checkBackendHealth(): Promise<HealthResponse> {
  const response = await safeFetch(`${API_V1_URL}/health`, {
    method: "GET",
    cache: "no-store",
  });

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }

  return (await response.json()) as HealthResponse;
}

export interface CustomizeResumeParams {
  file: File;
  jobDescription: string;
  sections: CustomizationSection[];
  tone: CustomizationTone;
}

export async function customizeResume({
  file,
  jobDescription,
  sections,
  tone,
}: CustomizeResumeParams): Promise<CustomizeResumeResponse> {
  const formData = new FormData();
  formData.append("resume_file", file);
  formData.append("job_description", jobDescription);
  formData.append("tone", tone);
  if (sections.length > 0) {
    formData.append("sections", sections.join(","));
  }

  const response = await safeFetch(`${API_V1_URL}/resumes/customize`, {
    method: "POST",
    headers: authHeaders(),
    body: formData,
  });

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }

  return (await response.json()) as CustomizeResumeResponse;
}

export interface StreamCustomizeCallbacks {
  onStatus?: (stage: string, message: string) => void;
  onChunk?: (delta: string, charsReceived: number) => void;
}

export async function customizeResumeStream(
  { file, jobDescription, sections, tone }: CustomizeResumeParams,
  callbacks: StreamCustomizeCallbacks = {}
): Promise<CustomizeResumeResponse> {
  const formData = new FormData();
  formData.append("resume_file", file);
  formData.append("job_description", jobDescription);
  formData.append("tone", tone);
  if (sections.length > 0) {
    formData.append("sections", sections.join(","));
  }

  const response = await safeFetch(`${API_V1_URL}/resumes/customize/stream`, {
    method: "POST",
    body: formData,
    headers: authHeaders({ Accept: "text/event-stream" }),
  });

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }

  const reader = response.body?.getReader();
  if (!reader) {
    throw new ApiClientError(
      "Streaming is not supported by this browser.",
      0,
      "stream_error"
    );
  }

  const decoder = new TextDecoder();
  let buffer = "";
  let finalResult: CustomizeResumeResponse | null = null;

  const processFrame = (rawFrame: string) => {
    const lines = rawFrame.split(/\r?\n/);
    let eventName = "message";
    const dataLines: string[] = [];

    for (const line of lines) {
      if (line.startsWith("event:")) {
        eventName = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice(5).trimStart());
      }
    }

    if (dataLines.length === 0) return;
    const payloadStr = dataLines.join("\n");
    const payload = JSON.parse(payloadStr) as Record<string, unknown>;

    if (eventName === "status") {
      callbacks.onStatus?.(
        String(payload.stage ?? ""),
        String(payload.message ?? "")
      );
    } else if (eventName === "chunk") {
      callbacks.onChunk?.(
        String(payload.delta ?? ""),
        Number(payload.chars_received ?? 0)
      );
    } else if (eventName === "complete") {
      finalResult = payload as unknown as CustomizeResumeResponse;
    } else if (eventName === "error") {
      throw new ApiClientError(
        String(payload.message ?? "Streaming failed."),
        Number(payload.status_code ?? 500),
        String(payload.code ?? "stream_error")
      );
    }
  };

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let boundary = buffer.indexOf("\n\n");
    while (boundary !== -1) {
      const frame = buffer.slice(0, boundary).trim();
      buffer = buffer.slice(boundary + 2);
      if (frame) processFrame(frame);
      boundary = buffer.indexOf("\n\n");
    }
  }

  if (buffer.trim()) {
    processFrame(buffer.trim());
  }

  if (!finalResult) {
    throw new ApiClientError(
      "The stream ended before a tailored resume was returned.",
      502,
      "stream_incomplete"
    );
  }

  return finalResult;
}

export async function exportResume(params: {
  customizedResume: CustomizedResumeContent;
  format: ExportFormat;
  filename: string;
}): Promise<{ blob: Blob; filename: string }> {
  const response = await safeFetch(`${API_V1_URL}/resumes/export`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      customized_resume: params.customizedResume,
      format: params.format,
      filename: params.filename,
    }),
  });

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }

  const disposition = response.headers.get("content-disposition") ?? "";
  const match = disposition.match(/filename="([^"]+)"/);
  const downloadFilename = match?.[1] ?? `${params.filename}.${params.format}`;
  const blob = await response.blob();

  return { blob, filename: downloadFilename };
}

export async function generateCoverLetter(params: {
  resumeText: string;
  jobDescription: string;
  tone: CustomizationTone;
}): Promise<CoverLetterResponse> {
  const response = await safeFetch(`${API_V1_URL}/resumes/cover-letter`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      resume_text: params.resumeText,
      job_description: params.jobDescription,
      tone: params.tone,
    }),
  });

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }

  return (await response.json()) as CoverLetterResponse;
}

export async function registerUser(params: {
  email: string;
  fullName: string;
  password: string;
}): Promise<AuthTokenResponse> {
  const response = await safeFetch(`${API_V1_URL}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      email: params.email,
      full_name: params.fullName,
      password: params.password,
    }),
  });
  if (!response.ok) throw await parseErrorResponse(response);
  const data = (await response.json()) as AuthTokenResponse;
  setStoredAuthToken(data.access_token);
  return data;
}

export async function loginUser(params: {
  email: string;
  password: string;
}): Promise<AuthTokenResponse> {
  const response = await safeFetch(`${API_V1_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!response.ok) throw await parseErrorResponse(response);
  const data = (await response.json()) as AuthTokenResponse;
  setStoredAuthToken(data.access_token);
  return data;
}

export async function fetchCurrentUser(): Promise<UserProfile> {
  const response = await safeFetch(`${API_V1_URL}/auth/me`, {
    method: "GET",
    headers: authHeaders(),
    cache: "no-store",
  });
  if (!response.ok) throw await parseErrorResponse(response);
  return (await response.json()) as UserProfile;
}

export async function listHistory(): Promise<HistorySummaryItem[]> {
  const response = await safeFetch(`${API_V1_URL}/history`, {
    method: "GET",
    headers: authHeaders(),
    cache: "no-store",
  });
  if (!response.ok) throw await parseErrorResponse(response);
  return (await response.json()) as HistorySummaryItem[];
}

export async function getHistoryDetail(
  historyId: string
): Promise<HistoryDetailResponse> {
  const response = await safeFetch(`${API_V1_URL}/history/${historyId}`, {
    method: "GET",
    headers: authHeaders(),
    cache: "no-store",
  });
  if (!response.ok) throw await parseErrorResponse(response);
  return (await response.json()) as HistoryDetailResponse;
}

export async function deleteHistoryItem(historyId: string): Promise<void> {
  const response = await safeFetch(`${API_V1_URL}/history/${historyId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  if (!response.ok) throw await parseErrorResponse(response);
}
