"use client";

import { Fragment, useMemo, useState } from "react";
import {
  CheckIcon,
  CopyIcon,
  DownloadIcon,
  SparklesIcon,
} from "@/components/icons";
import type { CustomizedResumeContent, ExportFormat } from "@/types/resume";

interface TailoredResumeViewProps {
  resume: CustomizedResumeContent;
  matchedKeywords?: string[];
  exportingFormat: ExportFormat | null;
  onExport: (format: ExportFormat) => Promise<void>;
  onUpdateResume?: (updated: CustomizedResumeContent) => void;
}

function resolveContactHref(
  kind: "portfolio" | "github" | "email" | "phone" | "linkedin",
  rawValue: string
): string | null {
  const value = rawValue.trim();
  if (!value) return null;

  if (kind === "email") {
    const clean = value.replace(/^mailto:/i, "").trim();
    return clean.includes("@") ? `mailto:${clean}` : null;
  }

  if (kind === "phone") {
    const digits = value.replace(/[^\d+]/g, "");
    return digits ? `tel:${digits}` : null;
  }

  if (/^https?:\/\//i.test(value)) {
    return value;
  }

  if (kind === "github" && !value.includes("/") && !value.includes(".")) {
    return `https://github.com/${value.replace(/^@/, "")}`;
  }

  if (kind === "linkedin" && !value.includes("/") && !value.includes(".")) {
    return `https://www.linkedin.com/in/${value.replace(/^@/, "")}`;
  }

  return `https://${value.replace(/^\/+/, "")}`;
}

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function renderHighlightedText(
  text: string,
  keywords: string[],
  enabled: boolean
): React.ReactNode {
  if (!enabled || keywords.length === 0 || !text) {
    return text;
  }

  const sorted = [...new Set(keywords.filter((k) => k.trim().length > 1))].sort(
    (a, b) => b.length - a.length
  );
  if (sorted.length === 0) return text;

  const regex = new RegExp(`(${sorted.map(escapeRegExp).join("|")})`, "gi");
  const parts = text.split(regex);

  return parts.map((part, idx) => {
    const isMatch = sorted.some(
      (kw) => kw.toLowerCase() === part.toLowerCase()
    );
    if (isMatch) {
      return (
        <mark
          key={idx}
          className="rounded-xs bg-indigo-100/80 px-0.5 font-semibold text-indigo-950"
        >
          {part}
        </mark>
      );
    }
    return <Fragment key={idx}>{part}</Fragment>;
  });
}

function SectionHeading({ title }: { title: string }) {
  return (
    <h3 className="border-b border-slate-900 pb-0.5 text-[13px] font-bold tracking-wider text-slate-950 uppercase">
      {title}
    </h3>
  );
}

export function TailoredResumeView({
  resume,
  matchedKeywords = [],
  exportingFormat,
  onExport,
  onUpdateResume,
}: TailoredResumeViewProps) {
  const [copied, setCopied] = useState(false);
  const [highlightKeywords, setHighlightKeywords] = useState(true);
  const [isEditing, setIsEditing] = useState(false);

  const skillCategories = useMemo(
    () => (resume.skill_categories ?? []).filter((g) => g.items.length > 0),
    [resume.skill_categories]
  );

  const leftLinks = useMemo(() => {
    const items: Array<{ label: string; value: string; href: string | null }> = [];
    if (resume.portfolio) {
      items.push({
        label: "Portfolio",
        value: resume.portfolio,
        href: resolveContactHref("portfolio", resume.portfolio),
      });
    }
    if (resume.github) {
      items.push({
        label: "GitHub",
        value: resume.github,
        href: resolveContactHref("github", resume.github),
      });
    }
    return items;
  }, [resume.portfolio, resume.github]);

  const rightLinks = useMemo(() => {
    const items: Array<{ label: string; value: string; href: string | null }> = [];
    if (resume.email) {
      items.push({
        label: "Email",
        value: resume.email,
        href: resolveContactHref("email", resume.email),
      });
    }
    if (resume.phone) {
      items.push({
        label: "Mobile",
        value: resume.phone,
        href: resolveContactHref("phone", resume.phone),
      });
    }
    if (resume.linkedin) {
      items.push({
        label: "LinkedIn",
        value: resume.linkedin,
        href: resolveContactHref("linkedin", resume.linkedin),
      });
    }
    return items;
  }, [resume.email, resume.phone, resume.linkedin]);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(resume.plain_text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  const updateField = <K extends keyof CustomizedResumeContent>(
    field: K,
    value: CustomizedResumeContent[K]
  ) => {
    onUpdateResume?.({ ...resume, [field]: value });
  };

  const updateSummary = (summary: string) => {
    updateField("summary", summary);
  };

  const updateExperienceBullet = (
    expIndex: number,
    bulletIndex: number,
    value: string
  ) => {
    const nextExp = resume.experience.map((item, idx) => {
      if (idx !== expIndex) return item;
      const nextBullets = item.bullets.map((b, bIdx) =>
        bIdx === bulletIndex ? value : b
      );
      return { ...item, bullets: nextBullets };
    });
    onUpdateResume?.({ ...resume, experience: nextExp });
  };

  const updateSkillCategoryItems = (catIndex: number, raw: string) => {
    const items = raw
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    const nextCats = (resume.skill_categories ?? []).map((cat, idx) =>
      idx === catIndex ? { ...cat, items } : cat
    );
    const flatSkills = nextCats.flatMap((c) => c.items);
    onUpdateResume?.({
      ...resume,
      skill_categories: nextCats,
      skills: flatSkills.length > 0 ? flatSkills : resume.skills,
    });
  };

  return (
    <div className="space-y-4">
      <div className="sticky top-0 z-10 flex flex-wrap items-center justify-between gap-2.5 rounded-xl border border-slate-200 bg-slate-50/95 px-3.5 py-2.5 backdrop-blur-xs">
        <div className="flex flex-wrap items-center gap-2">
          {matchedKeywords.length > 0 && (
            <button
              type="button"
              aria-pressed={highlightKeywords}
              onClick={() => setHighlightKeywords((prev) => !prev)}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition ${
                highlightKeywords
                  ? "border-indigo-300 bg-indigo-50 text-indigo-800"
                  : "border-slate-300 bg-white text-slate-700 hover:bg-slate-100"
              }`}
            >
              <SparklesIcon className="h-3.5 w-3.5" />
              Highlight Keywords
            </button>
          )}

          {onUpdateResume && (
            <button
              type="button"
              aria-pressed={isEditing}
              onClick={() => setIsEditing((prev) => !prev)}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition ${
                isEditing
                  ? "border-emerald-300 bg-emerald-50 text-emerald-800"
                  : "border-slate-300 bg-white text-slate-700 hover:bg-slate-100"
              }`}
            >
              {isEditing ? "Done Editing" : "Quick Edit"}
            </button>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={handleCopy}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100"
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

          {(["pdf", "docx", "txt"] as const).map((fmt) => {
            const isBusy = exportingFormat === fmt;
            return (
              <button
                key={fmt}
                type="button"
                disabled={exportingFormat !== null}
                onClick={() => void onExport(fmt)}
                className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-2.5 py-1.5 text-xs font-medium text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
              >
                <DownloadIcon className="h-3.5 w-3.5" />
                {isBusy ? `${fmt.toUpperCase()}…` : fmt.toUpperCase()}
              </button>
            );
          })}
        </div>
      </div>

      {/* Classic Single-Column ATS Resume Paper Sheet */}
      <article className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 text-slate-900 shadow-xs sm:p-8">
        {/* Two-column ATS Header */}
        {isEditing ? (
          <header className="grid gap-2.5 rounded-lg border border-indigo-200 bg-indigo-50/20 p-3 sm:grid-cols-2">
            <label className="text-xs font-medium text-slate-700 sm:col-span-2">
              Full Name
              <input
                type="text"
                value={resume.full_name}
                onChange={(e) => updateField("full_name", e.target.value)}
                className="mt-1 w-full rounded-md border border-indigo-300 bg-white px-2.5 py-1.5 text-sm font-semibold text-slate-900 focus:border-indigo-500 focus:outline-none"
              />
            </label>
            <label className="text-xs font-medium text-slate-700">
              Portfolio URL
              <input
                type="text"
                value={resume.portfolio ?? ""}
                placeholder="https://yourportfolio.com"
                onChange={(e) => updateField("portfolio", e.target.value)}
                className="mt-1 w-full rounded-md border border-indigo-300 bg-white px-2.5 py-1 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
              />
            </label>
            <label className="text-xs font-medium text-slate-700">
              Email
              <input
                type="email"
                value={resume.email ?? ""}
                placeholder="you@example.com"
                onChange={(e) => updateField("email", e.target.value)}
                className="mt-1 w-full rounded-md border border-indigo-300 bg-white px-2.5 py-1 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
              />
            </label>
            <label className="text-xs font-medium text-slate-700">
              GitHub (handle or URL)
              <input
                type="text"
                value={resume.github ?? ""}
                placeholder="https://github.com/username"
                onChange={(e) => updateField("github", e.target.value)}
                className="mt-1 w-full rounded-md border border-indigo-300 bg-white px-2.5 py-1 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
              />
            </label>
            <label className="text-xs font-medium text-slate-700">
              Mobile
              <input
                type="text"
                value={resume.phone ?? ""}
                placeholder="+91-00000-00000"
                onChange={(e) => updateField("phone", e.target.value)}
                className="mt-1 w-full rounded-md border border-indigo-300 bg-white px-2.5 py-1 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
              />
            </label>
            <label className="text-xs font-medium text-slate-700 sm:col-span-2">
              LinkedIn (handle or URL)
              <input
                type="text"
                value={resume.linkedin ?? ""}
                placeholder="https://www.linkedin.com/in/username"
                onChange={(e) => updateField("linkedin", e.target.value)}
                className="mt-1 w-full rounded-md border border-indigo-300 bg-white px-2.5 py-1 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
              />
            </label>
          </header>
        ) : (
          <header className="flex flex-col justify-between gap-2 sm:flex-row sm:items-start">
            <div>
              {resume.full_name && (
                <h2 className="text-2xl font-bold tracking-tight text-slate-950">
                  {resume.full_name}
                </h2>
              )}
              {leftLinks.length > 0 ? (
                <div className="mt-1 space-y-0.5 text-xs text-slate-700">
                  {leftLinks.map((item) => (
                    <p key={item.label}>
                      <span className="font-medium">{item.label}:</span>{" "}
                      {item.href ? (
                        <a
                          href={item.href}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-indigo-700 underline-offset-2 hover:underline"
                        >
                          {item.value}
                        </a>
                      ) : (
                        item.value
                      )}
                    </p>
                  ))}
                </div>
              ) : (
                resume.contact_info && (
                  <p className="mt-1 text-xs text-slate-700">
                    {resume.contact_info}
                  </p>
                )
              )}
            </div>

            {rightLinks.length > 0 && (
              <div className="space-y-0.5 text-xs text-slate-700 sm:text-right">
                {rightLinks.map((item) => (
                  <p key={item.label}>
                    <span className="font-medium">{item.label}:</span>{" "}
                    {item.href ? (
                      <a
                        href={item.href}
                        target={
                          item.href.startsWith("http") ? "_blank" : undefined
                        }
                        rel={
                          item.href.startsWith("http")
                            ? "noopener noreferrer"
                            : undefined
                        }
                        className="text-indigo-700 underline-offset-2 hover:underline"
                      >
                        {item.value}
                      </a>
                    ) : (
                      item.value
                    )}
                  </p>
                ))}
              </div>
            )}
          </header>
        )}

        {/* Summary */}
        {resume.summary && (
          <section className="space-y-1.5">
            <SectionHeading title="Summary" />
            {isEditing ? (
              <textarea
                rows={4}
                value={resume.summary}
                onChange={(e) => updateSummary(e.target.value)}
                aria-label="Edit professional summary"
                className="w-full rounded-lg border border-indigo-300 bg-indigo-50/20 p-2.5 text-[13px] leading-relaxed text-slate-900 focus:border-indigo-500 focus:outline-none"
              />
            ) : (
              <p className="text-[13px] leading-relaxed text-slate-800">
                {renderHighlightedText(
                  resume.summary,
                  matchedKeywords,
                  highlightKeywords
                )}
              </p>
            )}
          </section>
        )}

        {/* Technical Skills (Categorized) */}
        {(skillCategories.length > 0 || resume.skills.length > 0) && (
          <section className="space-y-1.5">
            <SectionHeading title="Technical Skills" />
            {skillCategories.length > 0 ? (
              <ul className="list-disc space-y-1 pl-5 text-[13px] leading-snug text-slate-800">
                {skillCategories.map((group, idx) => (
                  <li key={`${group.category}-${idx}`}>
                    <span className="font-semibold text-slate-950">
                      {group.category}:
                    </span>{" "}
                    {isEditing ? (
                      <input
                        type="text"
                        value={group.items.join(", ")}
                        onChange={(e) =>
                          updateSkillCategoryItems(idx, e.target.value)
                        }
                        aria-label={`Edit ${group.category} skills`}
                        className="mt-1 w-full rounded-md border border-indigo-300 bg-indigo-50/20 px-2 py-1 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
                      />
                    ) : (
                      renderHighlightedText(
                        group.items.join(", "),
                        matchedKeywords,
                        highlightKeywords
                      )
                    )}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-[13px] leading-relaxed text-slate-800">
                {renderHighlightedText(
                  resume.skills.join(", "),
                  matchedKeywords,
                  highlightKeywords
                )}
              </p>
            )}
          </section>
        )}

        {/* Experience */}
        {resume.experience.length > 0 && (
          <section className="space-y-3">
            <SectionHeading title="Experience" />
            <div className="space-y-3.5">
              {resume.experience.map((item, idx) => (
                <div
                  key={`${item.company}-${item.role}-${idx}`}
                  className="space-y-1"
                >
                  <div className="flex flex-wrap items-baseline justify-between gap-x-4">
                    <h4 className="text-[13.5px] font-bold text-slate-950">
                      {item.company || item.role}
                    </h4>
                    {item.location && (
                      <span className="text-xs text-slate-700">
                        {item.location}
                      </span>
                    )}
                  </div>
                  {(item.company || item.duration) && (
                    <div className="flex flex-wrap items-baseline justify-between gap-x-4 text-[13px] italic text-slate-800">
                      <span>{item.company ? item.role : ""}</span>
                      {item.duration && <span>{item.duration}</span>}
                    </div>
                  )}
                  {item.bullets.length > 0 && (
                    <ul className="list-disc space-y-1 pl-5 text-[13px] leading-snug text-slate-800">
                      {item.bullets.map((bullet, bIdx) => (
                        <li key={bIdx}>
                          {isEditing ? (
                            <input
                              type="text"
                              value={bullet}
                              onChange={(e) =>
                                updateExperienceBullet(idx, bIdx, e.target.value)
                              }
                              aria-label={`Edit bullet ${bIdx + 1} for ${item.role}`}
                              className="w-full rounded-md border border-indigo-300 bg-indigo-50/20 px-2 py-1 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
                            />
                          ) : (
                            renderHighlightedText(
                              bullet,
                              matchedKeywords,
                              highlightKeywords
                            )
                          )}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Projects */}
        {resume.projects.length > 0 && (
          <section className="space-y-2">
            <SectionHeading title="Projects" />
            <ul className="list-disc space-y-1.5 pl-5 text-[13px] leading-snug text-slate-800">
              {resume.projects.map((project, idx) => (
                <li key={`${project.name}-${idx}`}>
                  <span className="font-bold text-slate-950">
                    {project.name}
                    {project.technologies.length > 0
                      ? ` (${project.technologies.join(", ")})`
                      : ""}
                  </span>
                  {project.description ? (
                    <>
                      {": "}
                      {renderHighlightedText(
                        project.description,
                        matchedKeywords,
                        highlightKeywords
                      )}
                    </>
                  ) : null}
                  {project.bullets.length > 0 && (
                    <ul className="mt-1 list-[circle] space-y-0.5 pl-5">
                      {project.bullets.map((bullet, bIdx) => (
                        <li key={bIdx}>
                          {renderHighlightedText(
                            bullet,
                            matchedKeywords,
                            highlightKeywords
                          )}
                        </li>
                      ))}
                    </ul>
                  )}
                </li>
              ))}
            </ul>
          </section>
        )}

        {/* Education */}
        {resume.education.length > 0 && (
          <section className="space-y-2">
            <SectionHeading title="Education" />
            <div className="space-y-2">
              {resume.education.map((edu, idx) => (
                <div key={`${edu.institution}-${idx}`} className="space-y-0.5">
                  <div className="flex flex-wrap items-baseline justify-between gap-x-4">
                    <span className="text-[13.5px] font-bold text-slate-950">
                      {edu.institution}
                    </span>
                    {edu.location && (
                      <span className="text-xs text-slate-700">
                        {edu.location}
                      </span>
                    )}
                  </div>
                  <div className="flex flex-wrap items-baseline justify-between gap-x-4 text-[13px] italic text-slate-800">
                    <span>{edu.degree}</span>
                    {edu.year && <span>{edu.year}</span>}
                  </div>
                  {edu.details && (
                    <p className="text-xs text-slate-600">{edu.details}</p>
                  )}
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Certifications */}
        {resume.certifications.length > 0 && (
          <section className="space-y-1.5">
            <SectionHeading title="Certifications" />
            <ul className="list-disc space-y-1 pl-5 text-[13px] text-slate-800">
              {resume.certifications.map((cert, idx) => (
                <li key={idx}>{cert}</li>
              ))}
            </ul>
          </section>
        )}

        {/* Honors and Awards */}
        {(resume.honors_and_awards?.length ?? 0) > 0 && (
          <section className="space-y-1.5">
            <SectionHeading title="Honors and Awards" />
            <ul className="list-disc space-y-1 pl-5 text-[13px] text-slate-800">
              {resume.honors_and_awards?.map((award, idx) => (
                <li key={idx}>{award}</li>
              ))}
            </ul>
          </section>
        )}

        {/* Volunteer Experience */}
        {(resume.volunteer_experience?.length ?? 0) > 0 && (
          <section className="space-y-1.5">
            <SectionHeading title="Volunteer Experience" />
            <ul className="list-disc space-y-1 pl-5 text-[13px] text-slate-800">
              {resume.volunteer_experience?.map((vol, idx) => (
                <li key={idx}>{vol}</li>
              ))}
            </ul>
          </section>
        )}
      </article>
    </div>
  );
}
