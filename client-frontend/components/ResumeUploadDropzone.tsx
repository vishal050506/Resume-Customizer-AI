"use client";

import { useId, useRef, useState } from "react";
import { FileTextIcon, UploadCloudIcon, XIcon } from "@/components/icons";
import { formatBytes } from "@/lib/diff";

const MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024; // 5 MB
const ALLOWED_EXTENSIONS = [".pdf", ".docx"];

interface ResumeUploadDropzoneProps {
  file: File | null;
  error: string | null;
  onFileSelect: (file: File | null, error: string | null) => void;
}

function validateResumeFile(candidate: File): string | null {
  const lowerName = candidate.name.toLowerCase();
  const hasAllowedExtension = ALLOWED_EXTENSIONS.some((ext) =>
    lowerName.endsWith(ext)
  );
  if (!hasAllowedExtension) {
    return "Unsupported file type. Please upload a PDF (.pdf) or Word (.docx) file.";
  }
  if (candidate.size === 0) {
    return "The selected file is empty. Please choose a valid resume.";
  }
  if (candidate.size > MAX_FILE_SIZE_BYTES) {
    return "File exceeds the 5 MB limit. Please upload a smaller PDF or DOCX file.";
  }
  return null;
}

export function ResumeUploadDropzone({
  file,
  error,
  onFileSelect,
}: ResumeUploadDropzoneProps) {
  const inputId = useId();
  const hintId = useId();
  const errorId = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);

  const handleCandidate = (candidate: File | null) => {
    if (!candidate) return;
    const validationError = validateResumeFile(candidate);
    if (validationError) {
      onFileSelect(null, validationError);
      if (inputRef.current) inputRef.current.value = "";
      return;
    }
    onFileSelect(candidate, null);
  };

  const clearFile = () => {
    onFileSelect(null, null);
    if (inputRef.current) inputRef.current.value = "";
  };

  return (
    <div className="space-y-2">
      <div className="flex items-baseline justify-between gap-2">
        <label
          htmlFor={inputId}
          className="block text-sm font-semibold text-slate-900"
        >
          Resume Upload <span className="text-red-600">*</span>
        </label>
        <span id={hintId} className="text-xs text-slate-500">
          PDF or DOCX, up to 5 MB
        </span>
      </div>

      <input
        ref={inputRef}
        id={inputId}
        type="file"
        accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        aria-describedby={error ? `${hintId} ${errorId}` : hintId}
        aria-invalid={error ? "true" : "false"}
        onChange={(e) => handleCandidate(e.target.files?.[0] ?? null)}
        className="sr-only"
      />

      {!file ? (
        <div
          role="button"
          tabIndex={0}
          onClick={() => inputRef.current?.click()}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              inputRef.current?.click();
            }
          }}
          onDragOver={(e) => {
            e.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setIsDragging(false);
            handleCandidate(e.dataTransfer.files?.[0] ?? null);
          }}
          className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-4 py-4 text-center transition ${
            isDragging
              ? "border-indigo-500 bg-indigo-50/70"
              : error
              ? "border-red-400 bg-red-50/50 hover:border-red-500"
              : "border-slate-300 bg-slate-50/60 hover:border-indigo-400 hover:bg-indigo-50/30"
          }`}
        >
          <div className="mb-1.5 flex h-9 w-9 items-center justify-center rounded-full bg-indigo-100 text-indigo-600">
            <UploadCloudIcon className="h-4 w-4" />
          </div>
          <p className="text-sm font-medium text-slate-800">
            Drop your resume here, or{" "}
            <span className="text-indigo-600 underline underline-offset-2">
              browse files
            </span>
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Supports text-based PDF (.pdf) and Word (.docx)
          </p>
        </div>
      ) : (
        <div
          className={`flex items-center justify-between gap-3 rounded-xl border px-4 py-3 ${
            error
              ? "border-red-300 bg-red-50/50"
              : "border-indigo-200 bg-indigo-50/50"
          }`}
        >
          <div className="flex min-w-0 items-center gap-3">
            <div
              className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-white ${
                error ? "bg-red-600" : "bg-indigo-600"
              }`}
            >
              <FileTextIcon className="h-4 w-4" />
            </div>
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-slate-900">
                {file.name}
              </p>
              <p
                className={`text-xs ${
                  error ? "font-medium text-red-700" : "text-slate-600"
                }`}
              >
                {formatBytes(file.size)} ·{" "}
                {error ? "Invalid document" : "Ready to analyze"}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={clearFile}
            aria-label={`Remove ${file.name}`}
            className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-slate-500 transition hover:bg-white hover:text-slate-800"
          >
            <XIcon className="h-4 w-4" />
          </button>
        </div>
      )}

      {error && (
        <p id={errorId} className="text-xs font-medium text-red-600">
          Error: {error}
        </p>
      )}
    </div>
  );
}
