import type {
  CoverLetterResponse,
  CustomizationSection,
  CustomizationTone,
  CustomizedResumeContent,
  CustomizeResumeResponse,
  ExportFormat,
  HealthResponse,
} from "@/types/resume";

const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000"
).replace(/\/+$/, "");

const API_V1_URL = `${API_BASE_URL}/api/v1`;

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
    body: formData,
  });

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }

  return (await response.json()) as CustomizeResumeResponse;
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
