"use client";

import { useMemo, useState } from "react";
import { computeLineDiff } from "@/lib/diff";

interface DiffCompareViewProps {
  originalText: string;
  tailoredText: string;
}

export function DiffCompareView({
  originalText,
  tailoredText,
}: DiffCompareViewProps) {
  const [mode, setMode] = useState<"unified" | "side-by-side">("unified");
  const diffLines = useMemo(
    () => computeLineDiff(originalText, tailoredText),
    [originalText, tailoredText]
  );

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-slate-600">
          Comparing extracted original resume text against tailored plain-text output.
        </p>
        <div className="inline-flex rounded-lg border border-slate-200 bg-slate-100 p-0.5 text-xs">
          <button
            type="button"
            onClick={() => setMode("unified")}
            className={`rounded-md px-2.5 py-1 font-medium transition ${
              mode === "unified"
                ? "bg-white text-slate-900 shadow-xs"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Unified Diff
          </button>
          <button
            type="button"
            onClick={() => setMode("side-by-side")}
            className={`rounded-md px-2.5 py-1 font-medium transition ${
              mode === "side-by-side"
                ? "bg-white text-slate-900 shadow-xs"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Side-by-Side
          </button>
        </div>
      </div>

      {mode === "unified" ? (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white font-mono text-xs leading-relaxed">
          {diffLines.map((line, idx) => {
            const style =
              line.type === "added"
                ? "bg-emerald-50 text-emerald-900 border-l-4 border-emerald-500"
                : line.type === "removed"
                ? "bg-red-50 text-red-900 border-l-4 border-red-400"
                : "text-slate-600 border-l-4 border-transparent";
            const prefix =
              line.type === "added" ? "+" : line.type === "removed" ? "-" : " ";

            return (
              <div
                key={idx}
                className={`whitespace-pre-wrap px-3 py-0.5 ${style}`}
              >
                <span className="mr-2 inline-block w-3 select-none font-bold opacity-70">
                  {prefix}
                </span>
                {line.text || " "}
              </div>
            );
          })}
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
            <h3 className="mb-2 text-xs font-bold tracking-wider text-slate-600 uppercase">
              Original Extracted Text
            </h3>
            <pre className="overflow-x-auto whitespace-pre-wrap font-mono text-xs leading-relaxed text-slate-700">
              {originalText}
            </pre>
          </div>
          <div className="rounded-xl border border-indigo-200 bg-indigo-50/30 p-4">
            <h3 className="mb-2 text-xs font-bold tracking-wider text-indigo-700 uppercase">
              Tailored Plain Text
            </h3>
            <pre className="overflow-x-auto whitespace-pre-wrap font-mono text-xs leading-relaxed text-slate-800">
              {tailoredText}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
