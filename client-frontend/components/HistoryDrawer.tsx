"use client";

import { FileTextIcon, XIcon } from "@/components/icons";
import type { HistorySummaryItem } from "@/types/resume";

interface HistoryDrawerProps {
  open: boolean;
  items: HistorySummaryItem[];
  isLoading: boolean;
  onClose: () => void;
  onSelect: (historyId: string) => Promise<void>;
  onDelete: (historyId: string) => Promise<void>;
}

export function HistoryDrawer({
  open,
  items,
  isLoading,
  onClose,
  onSelect,
  onDelete,
}: HistoryDrawerProps) {
  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="history-drawer-title"
      className="fixed inset-0 z-50 flex justify-end bg-slate-950/40 backdrop-blur-xs"
    >
      <div className="flex h-full w-full max-w-md flex-col border-l border-slate-200 bg-white shadow-xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div>
            <h2
              id="history-drawer-title"
              className="text-base font-bold text-slate-950"
            >
              Saved Resume History
            </h2>
            <p className="text-xs text-slate-500">
              Click any past run to load it into the workspace
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close history drawer"
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
          >
            <XIcon className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4">
          {isLoading ? (
            <p className="py-10 text-center text-xs text-slate-500">
              Loading saved history…
            </p>
          ) : items.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-8 text-center">
              <FileTextIcon className="mx-auto mb-2 h-7 w-7 text-slate-400" />
              <p className="text-sm font-medium text-slate-700">
                No saved resumes yet
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Customize a resume while signed in and it will appear here.
              </p>
            </div>
          ) : (
            <ul className="space-y-3">
              {items.map((item) => (
                <li
                  key={item.id}
                  className="rounded-xl border border-slate-200 bg-white p-3.5 transition hover:border-indigo-300"
                >
                  <div className="flex items-start justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => void onSelect(item.id)}
                      className="min-w-0 flex-1 text-left"
                    >
                      <p className="truncate text-sm font-semibold text-slate-900">
                        {item.filename}
                      </p>
                      <p className="mt-1 line-clamp-2 text-xs text-slate-600">
                        {item.job_description_snippet}
                      </p>
                      <div className="mt-2 flex flex-wrap items-center gap-2 text-[11px] font-medium">
                        <span className="rounded bg-emerald-50 px-2 py-0.5 text-emerald-700">
                          Match {item.match_score}%
                        </span>
                        <span className="rounded bg-indigo-50 px-2 py-0.5 text-indigo-700">
                          ATS {item.ats_score}%
                        </span>
                        <span className="text-slate-500">
                          {new Date(item.created_at).toLocaleDateString()}
                        </span>
                      </div>
                    </button>
                    <button
                      type="button"
                      onClick={() => void onDelete(item.id)}
                      aria-label={`Delete ${item.filename}`}
                      className="rounded-md p-1 text-slate-400 hover:bg-red-50 hover:text-red-600"
                    >
                      <XIcon className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}
