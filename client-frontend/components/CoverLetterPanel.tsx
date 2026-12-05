"use client";

import { useState } from "react";
import { CheckIcon, CopyIcon, SparklesIcon } from "@/components/icons";
import type { CoverLetterResponse } from "@/types/resume";

interface CoverLetterPanelProps {
  coverLetter: CoverLetterResponse | undefined;
  isGenerating: boolean;
  onGenerate: () => Promise<void>;
}

export function CoverLetterPanel({
  coverLetter,
  isGenerating,
  onGenerate,
}: CoverLetterPanelProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    if (!coverLetter) return;
    try {
      await navigator.clipboard.writeText(
        `Subject: ${coverLetter.subject_line}\n\n${coverLetter.cover_letter}`
      );
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  if (!coverLetter) {
    return (
      <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-slate-50/70 px-6 py-12 text-center">
        <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-full bg-indigo-100 text-indigo-600">
          <SparklesIcon className="h-5 w-5" />
        </div>
        <h3 className="text-sm font-semibold text-slate-900">
          Generate a Tailored Cover Letter
        </h3>
        <p className="mt-1 max-w-md text-xs leading-relaxed text-slate-600">
          Use your parsed resume and target job description to draft a concise, role-specific cover letter with Resume AI Engine.
        </p>
        <button
          type="button"
          disabled={isGenerating}
          onClick={() => void onGenerate()}
          className="mt-5 inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          <SparklesIcon className="h-4 w-4" />
          {isGenerating ? "Generating Cover Letter…" : "Generate Cover Letter"}
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3">
        <div className="min-w-0">
          <span className="text-xs font-medium text-slate-500">Subject: </span>
          <span className="text-xs font-semibold text-slate-900">
            {coverLetter.subject_line}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleCopy}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100"
          >
            {copied ? (
              <>
                <CheckIcon className="h-3.5 w-3.5 text-emerald-600" />
                Copied
              </>
            ) : (
              <>
                <CopyIcon className="h-3.5 w-3.5" />
                Copy
              </>
            )}
          </button>
          <button
            type="button"
            disabled={isGenerating}
            onClick={() => void onGenerate()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white transition hover:bg-indigo-700 disabled:opacity-60"
          >
            {isGenerating ? "Regenerating…" : "Regenerate"}
          </button>
        </div>
      </div>

      {coverLetter.key_talking_points.length > 0 && (
        <div className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-4">
          <h3 className="text-xs font-bold tracking-wider text-indigo-800 uppercase">
            Key Talking Points Emphasized
          </h3>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-slate-700">
            {coverLetter.key_talking_points.map((point, idx) => (
              <li key={idx}>{point}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-800">
          {coverLetter.cover_letter}
        </p>
      </div>
    </div>
  );
}
