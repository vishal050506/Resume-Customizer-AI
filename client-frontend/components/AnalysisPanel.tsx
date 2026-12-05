import { ScoreBadge } from "@/components/ScoreBadge";
import type { ResumeAnalysis } from "@/types/resume";

interface AnalysisPanelProps {
  analysis: ResumeAnalysis;
  onAddMissingKeyword?: (keyword: string) => void;
}

export function AnalysisPanel({
  analysis,
  onAddMissingKeyword,
}: AnalysisPanelProps) {
  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2">
        <ScoreBadge
          label="JD Match Score"
          score={analysis.match_score}
          subtitle="Original resume alignment with target JD"
        />
        <ScoreBadge
          label="ATS Readiness Score"
          score={analysis.ats_score}
          subtitle="Tailored keyword & structure check (Resume AI Engine)"
        />
      </div>

      <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
        <h3 className="text-xs font-bold tracking-wider text-slate-700 uppercase">
          Assessment Summary
        </h3>
        <p className="mt-1.5 text-sm leading-relaxed text-slate-700">
          {analysis.match_summary}
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-4">
          <h3 className="text-xs font-bold tracking-wider text-emerald-800 uppercase">
            Matched Keywords ({analysis.matched_keywords.length})
          </h3>
          {analysis.matched_keywords.length > 0 ? (
            <div className="mt-2.5 flex flex-wrap gap-1.5">
              {analysis.matched_keywords.map((kw) => (
                <span
                  key={kw}
                  className="rounded-md border border-emerald-200 bg-white px-2.5 py-1 text-xs font-medium text-emerald-800"
                >
                  {kw}
                </span>
              ))}
            </div>
          ) : (
            <p className="mt-2 text-xs text-emerald-700">No direct keyword matches detected.</p>
          )}
        </div>

        <div className="rounded-xl border border-amber-200 bg-amber-50/40 p-4">
          <h3 className="text-xs font-bold tracking-wider text-amber-900 uppercase">
            Suggested Missing Keywords ({analysis.missing_keywords.length})
          </h3>
          <p className="mt-1 text-xs text-amber-800">
            Click any skill you genuinely have to add it to your tailored resume.
          </p>
          {analysis.missing_keywords.length > 0 ? (
            <div className="mt-2.5 flex flex-wrap gap-1.5">
              {analysis.missing_keywords.map((kw) =>
                onAddMissingKeyword ? (
                  <button
                    key={kw}
                    type="button"
                    onClick={() => onAddMissingKeyword(kw)}
                    className="rounded-md border border-amber-300 bg-white px-2.5 py-1 text-xs font-medium text-amber-900 transition hover:border-indigo-400 hover:bg-indigo-50 hover:text-indigo-900"
                  >
                    + {kw}
                  </button>
                ) : (
                  <span
                    key={kw}
                    className="rounded-md border border-amber-200 bg-white px-2.5 py-1 text-xs font-medium text-amber-900"
                  >
                    + {kw}
                  </span>
                )
              )}
            </div>
          ) : (
            <p className="mt-2 text-xs text-amber-800">Great coverage — no major keyword gaps.</p>
          )}
        </div>
      </div>

      {analysis.change_highlights.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <h3 className="text-xs font-bold tracking-wider text-slate-700 uppercase">
            Key Improvements Made
          </h3>
          <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm text-slate-700">
            {analysis.change_highlights.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </div>
      )}

      {analysis.ats_recommendations.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <h3 className="text-xs font-bold tracking-wider text-slate-700 uppercase">
            ATS Recommendations
          </h3>
          <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm text-slate-700">
            {analysis.ats_recommendations.map((rec, idx) => (
              <li key={idx}>{rec}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
