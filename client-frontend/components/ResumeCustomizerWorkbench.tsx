"use client";

import { useEffect, useId, useRef, useState } from "react";
import { AnalysisPanel } from "@/components/AnalysisPanel";
import { AuthModal } from "@/components/AuthModal";
import { CoverLetterPanel } from "@/components/CoverLetterPanel";
import { DiffCompareView } from "@/components/DiffCompareView";
import { HistoryDrawer } from "@/components/HistoryDrawer";
import {
  AlertCircleIcon,
  FileTextIcon,
  SparklesIcon,
} from "@/components/icons";
import { ResumeUploadDropzone } from "@/components/ResumeUploadDropzone";
import { TailoredResumeView } from "@/components/TailoredResumeView";
import {
  ApiClientError,
  checkBackendHealth,
  customizeResumeStream,
  deleteHistoryItem,
  exportResume,
  fetchCurrentUser,
  generateCoverLetter,
  getHistoryDetail,
  getStoredAuthToken,
  listHistory,
  setStoredAuthToken,
} from "@/lib/api";
import type {
  CustomizationSection,
  CustomizationTone,
  ExportFormat,
  HistorySummaryItem,
  TailoredVersion,
  UserProfile,
} from "@/types/resume";

type OutputTabId = "resume" | "analysis" | "diff" | "cover-letter";

const SECTION_OPTIONS: Array<{ id: CustomizationSection; label: string }> = [
  { id: "summary", label: "Summary" },
  { id: "skills", label: "Skills" },
  { id: "experience", label: "Experience" },
  { id: "projects", label: "Projects" },
];

const TONE_OPTIONS: Array<{
  id: CustomizationTone;
  label: string;
  description: string;
}> = [
  { id: "professional", label: "Professional", description: "Balanced & clear" },
  { id: "concise", label: "Concise", description: "Tight & punchy" },
  { id: "executive", label: "Executive", description: "Leadership-focused" },
];

const OUTPUT_TABS: Array<{ id: OutputTabId; label: string }> = [
  { id: "resume", label: "Tailored Resume" },
  { id: "analysis", label: "Match & ATS Score" },
  { id: "diff", label: "Compare / Diff" },
  { id: "cover-letter", label: "Cover Letter" },
];

const SAMPLE_JD = `Senior Full Stack Engineer (Next.js & Python FastAPI)

We are looking for a Full Stack Engineer to design, build, and scale AI-powered web applications.

Responsibilities:
- Build responsive, accessible web interfaces with React, Next.js (App Router), and TypeScript.
- Architect and maintain RESTful APIs in Python using FastAPI and Pydantic.
- Integrate LLM APIs (such as Google Gemini) with structured outputs and resilient error handling.
- Containerize and deploy services using Docker, CI/CD pipelines, and cloud platforms.

Requirements:
- 3+ years of experience with TypeScript/React/Next.js and Python backend services.
- Strong understanding of API design, automated testing (Pytest), and PostgreSQL or relational databases.
- Experience with Tailwind CSS and modern web performance best practices.`;

export function ResumeCustomizerWorkbench() {
  const jdId = useId();
  const jdHintId = useId();
  const jdErrorId = useId();

  const jdRef = useRef<HTMLTextAreaElement>(null);
  const tabRefs = useRef<Record<OutputTabId, HTMLButtonElement | null>>({
    resume: null,
    analysis: null,
    diff: null,
    "cover-letter": null,
  });

  const [backendStatus, setBackendStatus] = useState<
    "checking" | "online" | "offline"
  >("checking");
  const [jobDescription, setJobDescription] = useState("");
  const [jdInvalid, setJdInvalid] = useState(false);
  const [jdTouched, setJdTouched] = useState(false);

  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);

  const [selectedSections, setSelectedSections] = useState<
    CustomizationSection[]
  >(["summary", "skills", "experience", "projects"]);
  const [tone, setTone] = useState<CustomizationTone>("professional");

  const [isCustomizing, setIsCustomizing] = useState(false);
  const [streamStageMessage, setStreamStageMessage] = useState("");
  const [streamChars, setStreamChars] = useState(0);
  const [isGeneratingCover, setIsGeneratingCover] = useState(false);
  const [exportingFormat, setExportingFormat] = useState<ExportFormat | null>(
    null
  );

  const [apiError, setApiError] = useState<string | null>(null);
  const [announcement, setAnnouncement] = useState("");

  const [versions, setVersions] = useState<TailoredVersion[]>([]);
  const [activeVersionId, setActiveVersionId] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<OutputTabId>("resume");

  const [currentUser, setCurrentUser] = useState<UserProfile | null>(null);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [historyDrawerOpen, setHistoryDrawerOpen] = useState(false);
  const [historyItems, setHistoryItems] = useState<HistorySummaryItem[]>([]);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);

  const activeVersion =
    versions.find((v) => v.id === activeVersionId) ?? versions[0] ?? null;

  useEffect(() => {
    let active = true;
    checkBackendHealth()
      .then(() => {
        if (active) setBackendStatus("online");
      })
      .catch(() => {
        if (active) setBackendStatus("offline");
      });

    if (getStoredAuthToken()) {
      fetchCurrentUser()
        .then((user) => {
          if (active) setCurrentUser(user);
        })
        .catch(() => {
          setStoredAuthToken(null);
        });
    }
    return () => {
      active = false;
    };
  }, []);

  const refreshHistory = async () => {
    setIsLoadingHistory(true);
    try {
      const items = await listHistory();
      setHistoryItems(items);
    } catch {
      // Non-fatal if token expired or offline.
    } finally {
      setIsLoadingHistory(false);
    }
  };

  const handleOpenHistory = () => {
    setHistoryDrawerOpen(true);
    void refreshHistory();
  };

  const handleSelectHistory = async (historyId: string) => {
    try {
      const detail = await getHistoryDetail(historyId);
      setJobDescription(detail.job_description);
      setJdTouched(true);
      setJdInvalid(false);
      const loadedVersion: TailoredVersion = {
        id: detail.id,
        createdAt: new Date(detail.created_at).toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
        tone: detail.tone,
        sections: ["summary", "skills", "experience", "projects"],
        result: detail.result,
      };
      setVersions((prev) => [
        loadedVersion,
        ...prev.filter((v) => v.id !== loadedVersion.id),
      ]);
      setActiveVersionId(loadedVersion.id);
      setActiveTab("resume");
      setHistoryDrawerOpen(false);
    } catch (err) {
      setApiError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to load saved history item."
      );
    }
  };

  const handleDeleteHistory = async (historyId: string) => {
    try {
      await deleteHistoryItem(historyId);
      setHistoryItems((prev) => prev.filter((item) => item.id !== historyId));
    } catch (err) {
      setApiError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to delete history item."
      );
    }
  };

  const handleSignOut = () => {
    setStoredAuthToken(null);
    setCurrentUser(null);
    setHistoryItems([]);
    setHistoryDrawerOpen(false);
  };

  const handleAddMissingKeyword = (keyword: string) => {
    if (!activeVersion) return;
    const resume = activeVersion.result.customized_resume;
    const existingCats = resume.skill_categories ?? [];

    let updatedCategories = existingCats;
    if (existingCats.length > 0) {
      updatedCategories = existingCats.map((cat, idx) =>
        idx === 0 &&
        !cat.items.some((item) => item.toLowerCase() === keyword.toLowerCase())
          ? { ...cat, items: [...cat.items, keyword] }
          : cat
      );
    } else {
      updatedCategories = [{ category: "Technical Skills", items: [keyword] }];
    }

    const updatedSkills = resume.skills.some(
      (s) => s.toLowerCase() === keyword.toLowerCase()
    )
      ? resume.skills
      : [...resume.skills, keyword];

    const updatedAnalysis = {
      ...activeVersion.result.analysis,
      matched_keywords: activeVersion.result.analysis.matched_keywords.includes(
        keyword
      )
        ? activeVersion.result.analysis.matched_keywords
        : [...activeVersion.result.analysis.matched_keywords, keyword],
      missing_keywords:
        activeVersion.result.analysis.missing_keywords.filter(
          (k) => k !== keyword
        ),
    };

    setVersions((prev) =>
      prev.map((v) =>
        v.id === activeVersion.id
          ? {
              ...v,
              result: {
                ...v.result,
                customized_resume: {
                  ...resume,
                  skill_categories: updatedCategories,
                  skills: updatedSkills,
                },
                analysis: updatedAnalysis,
              },
            }
          : v
      )
    );
    setAnnouncement(`Added ${keyword} to your tailored resume skills.`);
  };

  const syncJdValidity = (announceOnInvalid = false) => {
    const el = jdRef.current;
    if (!el) return true;
    const trimmedLen = el.value.trim().length;
    const valid = trimmedLen >= 50 && trimmedLen <= 25000;
    const shouldShowInvalid = !valid && (jdTouched || announceOnInvalid);
    setJdInvalid(shouldShowInvalid);

    if (shouldShowInvalid && announceOnInvalid) {
      setAnnouncement(
        "Job Description: Please paste at least 50 characters describing the role."
      );
    } else if (valid) {
      setAnnouncement("");
    }
    return valid;
  };

  const toggleSection = (sectionId: CustomizationSection) => {
    setSelectedSections((prev) => {
      if (prev.includes(sectionId)) {
        return prev.length > 1 ? prev.filter((item) => item !== sectionId) : prev;
      }
      return [...prev, sectionId];
    });
  };

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setApiError(null);
    setJdTouched(true);

    const isJdValid = syncJdValidity(true);
    if (!isJdValid) {
      jdRef.current?.focus();
      return;
    }

    if (!resumeFile) {
      setFileError("Please upload your resume as a PDF (.pdf) or Word (.docx) file.");
      return;
    }

    setIsCustomizing(true);
    setStreamStageMessage("Uploading and parsing your resume…");
    setStreamChars(0);
    setAnnouncement("Customizing your resume with Resume AI Engine. Please wait.");

    try {
      const result = await customizeResumeStream(
        {
          file: resumeFile,
          jobDescription,
          sections: selectedSections,
          tone,
        },
        {
          onStatus: (_stage, message) => {
            setStreamStageMessage(message);
          },
          onChunk: (_delta, charsReceived) => {
            setStreamChars(charsReceived);
          },
        }
      );

      const version: TailoredVersion = {
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        createdAt: new Date().toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
        tone,
        sections: [...selectedSections],
        result,
      };

      setVersions((prev) => [version, ...prev]);
      setActiveVersionId(version.id);
      setActiveTab("resume");
      setBackendStatus("online");
      setAnnouncement("Your tailored resume is ready.");
    } catch (err) {
      const message =
        err instanceof ApiClientError
          ? err.message
          : "Something went wrong while customizing your resume.";
      if (
        err instanceof ApiClientError &&
        [
          "invalid_resume_document",
          "resume_parse_error",
          "unsupported_file_type",
          "file_too_large",
        ].includes(err.code)
      ) {
        setFileError(message);
      }
      setApiError(message);
      setAnnouncement(`Error: ${message}`);
    } finally {
      setIsCustomizing(false);
    }
  };

  const handleExport = async (format: ExportFormat) => {
    if (!activeVersion) return;
    setApiError(null);
    setExportingFormat(format);

    try {
      const baseName = activeVersion.result.file_metadata.filename.replace(
        /\.(pdf|docx)$/i,
        ""
      );
      const { blob, filename } = await exportResume({
        customizedResume: activeVersion.result.customized_resume,
        format,
        filename: `${baseName}_tailored`,
      });

      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = filename;
      document.body.append(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      const message =
        err instanceof ApiClientError
          ? err.message
          : "Failed to export the tailored resume.";
      setApiError(message);
    } finally {
      setExportingFormat(null);
    }
  };

  const handleGenerateCoverLetter = async () => {
    if (!activeVersion) return;
    setApiError(null);
    setIsGeneratingCover(true);

    try {
      const coverLetter = await generateCoverLetter({
        resumeText: activeVersion.result.original_resume_text,
        jobDescription,
        tone: activeVersion.tone,
      });

      setVersions((prev) =>
        prev.map((v) =>
          v.id === activeVersion.id ? { ...v, coverLetter } : v
        )
      );
    } catch (err) {
      const message =
        err instanceof ApiClientError
          ? err.message
          : "Failed to generate cover letter.";
      setApiError(message);
    } finally {
      setIsGeneratingCover(false);
    }
  };

  const handleTabKeyDown = (
    event: React.KeyboardEvent<HTMLButtonElement>,
    currentIndex: number
  ) => {
    let nextIndex: number | null = null;
    if (event.key === "ArrowRight") {
      nextIndex = (currentIndex + 1) % OUTPUT_TABS.length;
    } else if (event.key === "ArrowLeft") {
      nextIndex = (currentIndex - 1 + OUTPUT_TABS.length) % OUTPUT_TABS.length;
    } else if (event.key === "Home") {
      nextIndex = 0;
    } else if (event.key === "End") {
      nextIndex = OUTPUT_TABS.length - 1;
    }

    if (nextIndex !== null) {
      event.preventDefault();
      const targetTab = OUTPUT_TABS[nextIndex];
      setActiveTab(targetTab.id);
      const btn = tabRefs.current[targetTab.id];
      btn?.focus();
      btn?.scrollIntoView({ block: "nearest", inline: "nearest" });
    }
  };

  const jdCount = jobDescription.trim().length;

  return (
    <div className="flex min-h-dvh flex-col lg:h-dvh lg:overflow-hidden">
      <div aria-live="polite" className="visually-hidden">
        {announcement}
      </div>

      <header className="shrink-0 border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-xs">
              <SparklesIcon className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-slate-950">
                Resume Customizer AI
              </h1>
              <p className="text-xs text-slate-600">
                Tailor your PDF or DOCX resume to any job description with AI
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {currentUser ? (
              <>
                <button
                  type="button"
                  onClick={handleOpenHistory}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100"
                >
                  Saved History
                </button>
                <button
                  type="button"
                  onClick={handleSignOut}
                  className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100"
                >
                  {currentUser.full_name} · Sign Out
                </button>
              </>
            ) : (
              <button
                type="button"
                onClick={() => setAuthModalOpen(true)}
                className="rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700 transition hover:bg-indigo-100"
              >
                Sign In / Save History
              </button>
            )}

            <div className="flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700">
              <span
                className={`h-2 w-2 rounded-full ${
                  backendStatus === "online"
                    ? "bg-emerald-500"
                    : backendStatus === "offline"
                    ? "bg-red-500"
                    : "bg-amber-400"
                }`}
                aria-hidden="true"
              />
              <span>
                API:{" "}
                {backendStatus === "online"
                  ? "Connected"
                  : backendStatus === "offline"
                  ? "Offline"
                  : "Checking…"}
              </span>
            </div>
          </div>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-7xl flex-1 flex-col px-4 py-4 sm:px-6 lg:min-h-0 lg:overflow-hidden lg:px-8 lg:py-5">
        {apiError && (
          <div
            role="alert"
            className="mb-4 flex shrink-0 items-start gap-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900"
          >
            <AlertCircleIcon className="mt-0.5 h-5 w-5 shrink-0 text-red-600" />
            <div className="flex-1">
              <p className="font-semibold">Unable to complete request</p>
              <p className="mt-0.5 text-xs text-red-800">{apiError}</p>
            </div>
            <button
              type="button"
              onClick={() => setApiError(null)}
              className="text-xs font-medium text-red-700 underline hover:text-red-900"
            >
              Dismiss
            </button>
          </div>
        )}

        <div className="grid gap-5 lg:min-h-0 lg:flex-1 lg:grid-cols-12">
          {/* Left Panel: Fits within desktop viewport; natural flow on mobile/tablet */}
          <section
            aria-label="Resume and Job Description Inputs"
            className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5 lg:col-span-5 lg:flex lg:h-full lg:min-h-0 lg:flex-col lg:overflow-y-auto"
          >
            <form
              noValidate
              onSubmit={handleSubmit}
              className="flex flex-col gap-4 lg:min-h-0 lg:flex-1"
            >
              <div className="shrink-0">
                <ResumeUploadDropzone
                  file={resumeFile}
                  error={fileError}
                  onFileSelect={(selected, err) => {
                    setResumeFile(selected);
                    setFileError(err);
                    setApiError(null);
                  }}
                />
              </div>

              <div className="flex flex-col gap-1.5 lg:min-h-[150px] lg:flex-1">
                <div className="flex shrink-0 items-baseline justify-between gap-2">
                  <label
                    htmlFor={jdId}
                    className="block text-sm font-semibold text-slate-900"
                  >
                    Job Description <span className="text-red-600">*</span>
                  </label>
                  <button
                    type="button"
                    onClick={() => {
                      setJobDescription(SAMPLE_JD);
                      setJdTouched(true);
                      setJdInvalid(false);
                      setApiError(null);
                    }}
                    className="text-xs font-medium text-indigo-600 hover:text-indigo-800"
                  >
                    Load sample JD
                  </button>
                </div>

                {/* Hint placed above input so popovers/keyboards do not obscure it */}
                <div className="flex shrink-0 items-center justify-between text-xs text-slate-500">
                  <span id={jdHintId}>
                    Paste the full role description (minimum 50 characters)
                  </span>
                  <span className="tabular-nums">{jdCount} chars</span>
                </div>

                <textarea
                  ref={jdRef}
                  id={jdId}
                  name="job_description"
                  rows={6}
                  required
                  minLength={50}
                  maxLength={25000}
                  value={jobDescription}
                  placeholder="Paste the job title, responsibilities, required skills, and qualifications here..."
                  aria-invalid={jdInvalid ? "true" : "false"}
                  aria-describedby={
                    jdInvalid ? `${jdHintId} ${jdErrorId}` : jdHintId
                  }
                  onChange={(e) => {
                    setJobDescription(e.target.value);
                    if (jdInvalid && e.target.value.trim().length >= 50) {
                      setJdInvalid(false);
                    }
                  }}
                  onBlur={() => {
                    setJdTouched(true);
                    const trimmed = jobDescription.trim().length;
                    if (trimmed > 0 && trimmed < 50) {
                      setJdInvalid(true);
                    } else if (trimmed >= 50) {
                      setJdInvalid(false);
                    }
                  }}
                  className={`validated-control min-h-[130px] w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm leading-relaxed text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 lg:min-h-0 lg:flex-1 lg:resize-none ${
                    jdInvalid ? "user-invalid-fallback" : ""
                  }`}
                />

                {jdInvalid && (
                  <p id={jdErrorId} className="shrink-0 text-xs font-medium text-red-600">
                    Error: Please enter a job description of at least 50 characters.
                  </p>
                )}
              </div>

              {/* Section-wise customization (Bonus) */}
              <fieldset className="shrink-0 space-y-2">
                <legend className="text-sm font-semibold text-slate-900">
                  Sections to Tailor
                </legend>
                <div className="grid grid-cols-2 gap-2">
                  {SECTION_OPTIONS.map((option) => {
                    const checked = selectedSections.includes(option.id);
                    return (
                      <label
                        key={option.id}
                        className={`brand-checkbox-label flex cursor-pointer items-center gap-2 rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                          checked
                            ? "border-indigo-300 bg-indigo-50/70 text-indigo-950"
                            : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
                        }`}
                      >
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggleSection(option.id)}
                          className="brand-checkbox h-4 w-4 rounded"
                        />
                        <span>{option.label}</span>
                      </label>
                    );
                  })}
                </div>
              </fieldset>

              {/* Tone Selector */}
              <fieldset className="shrink-0 space-y-2">
                <legend className="text-sm font-semibold text-slate-900">
                  Writing Tone
                </legend>
                <div className="grid grid-cols-1 gap-2 min-[420px]:grid-cols-3">
                  {TONE_OPTIONS.map((item) => {
                    const selected = tone === item.id;
                    return (
                      <label
                        key={item.id}
                        className={`cursor-pointer rounded-lg border px-2.5 py-1.5 text-center transition ${
                          selected
                            ? "border-indigo-500 bg-indigo-50/70 text-indigo-950 ring-1 ring-indigo-500"
                            : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                        }`}
                      >
                        <input
                          type="radio"
                          name="tone"
                          value={item.id}
                          checked={selected}
                          onChange={() => setTone(item.id)}
                          className="sr-only"
                        />
                        <span className="block text-xs font-semibold">
                          {item.label}
                        </span>
                        <span className="block text-[11px] text-slate-500">
                          {item.description}
                        </span>
                      </label>
                    );
                  })}
                </div>
              </fieldset>

              <button
                type="submit"
                disabled={isCustomizing}
                className="inline-flex w-full shrink-0 items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-indigo-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 disabled:cursor-not-allowed disabled:opacity-60"
              >
                <SparklesIcon className="h-4 w-4" />
                {isCustomizing
                  ? "Tailoring Resume…"
                  : "Customize Resume"}
              </button>
            </form>
          </section>

          {/* Right Panel: Independently scrollable on desktop */}
          <section
            aria-label="Tailored Resume Output"
            className="rounded-2xl border border-slate-200 bg-white shadow-xs lg:col-span-7 lg:flex lg:h-full lg:min-h-0 lg:flex-col lg:overflow-hidden"
          >
            {isCustomizing ? (
              <div
                role="status"
                className="flex flex-1 flex-col items-center justify-center px-6 py-20 text-center"
              >
                <div className="mb-4 h-10 w-10 animate-spin rounded-full border-3 border-indigo-200 border-t-indigo-600" />
                <h2 className="text-base font-semibold text-slate-900">
                  {streamStageMessage || "Analyzing Resume & Job Description…"}
                </h2>
                <p className="mt-1 max-w-sm text-xs leading-relaxed text-slate-600">
                  {streamChars > 0
                    ? `Streaming tailored resume (${streamChars.toLocaleString()} chars received)…`
                    : "Extracting your resume text and starting Resume AI Engine…"}
                </p>
              </div>
            ) : !activeVersion ? (
              <div className="flex flex-1 flex-col items-center justify-center px-6 py-20 text-center">
                <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-slate-100 text-slate-500">
                  <FileTextIcon className="h-6 w-6" />
                </div>
                <h2 className="text-base font-semibold text-slate-900">
                  Your tailored resume will appear here
                </h2>
                <p className="mt-1.5 max-w-md text-sm leading-relaxed text-slate-600">
                  Upload a PDF or DOCX resume and paste the target job description on the left to generate a tailored resume, ATS score, keyword gap analysis, diff view, and cover letter.
                </p>
              </div>
            ) : (
              <div className="flex flex-col lg:h-full lg:min-h-0">
                {/* Version switcher bar when multiple versions exist */}
                {versions.length > 1 && (
                  <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-slate-50 px-5 py-2.5 text-xs">
                    <span className="font-semibold text-slate-700">
                      Generated Versions ({versions.length})
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {versions.map((ver, idx) => (
                        <button
                          key={ver.id}
                          type="button"
                          onClick={() => setActiveVersionId(ver.id)}
                          className={`rounded-md px-2.5 py-1 font-medium transition ${
                            ver.id === activeVersion.id
                              ? "bg-indigo-600 text-white"
                              : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-100"
                          }`}
                        >
                          v{versions.length - idx} · {ver.tone} ({ver.createdAt})
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {/* Accessible single-row tablist pinned at top of right panel */}
                <div
                  role="tablist"
                  aria-label="Customized resume output views"
                  className="output-tablist shrink-0 bg-white px-3 sm:px-5"
                >
                  {OUTPUT_TABS.map((tab, index) => {
                    const isSelected = activeTab === tab.id;
                    return (
                      <button
                        key={tab.id}
                        ref={(el) => {
                          tabRefs.current[tab.id] = el;
                        }}
                        id={`tab-${tab.id}`}
                        type="button"
                        role="tab"
                        aria-selected={isSelected}
                        tabIndex={isSelected ? 0 : -1}
                        onClick={() => setActiveTab(tab.id)}
                        onKeyDown={(e) => handleTabKeyDown(e, index)}
                        className="output-tab"
                      >
                        {tab.label}
                      </button>
                    );
                  })}
                </div>

                {/* Scrollable output body on desktop */}
                <div className="lg:min-h-0 lg:flex-1 lg:overflow-y-auto">
                  {/* Tab panels: padding lives inside child wrappers per tabs guidance */}
                  <div
                    role="tabpanel"
                    aria-labelledby="tab-resume"
                    hidden={activeTab !== "resume"}
                    tabIndex={activeTab === "resume" ? 0 : undefined}
                  >
                    <div className="p-4 sm:p-6">
                      <TailoredResumeView
                        resume={activeVersion.result.customized_resume}
                        matchedKeywords={
                          activeVersion.result.analysis.matched_keywords
                        }
                        exportingFormat={exportingFormat}
                        onExport={handleExport}
                        onUpdateResume={(updated) => {
                          setVersions((prev) =>
                            prev.map((v) =>
                              v.id === activeVersion.id
                                ? {
                                    ...v,
                                    result: {
                                      ...v.result,
                                      customized_resume: updated,
                                    },
                                  }
                                : v
                            )
                          );
                        }}
                      />
                    </div>
                  </div>

                  <div
                    role="tabpanel"
                    aria-labelledby="tab-analysis"
                    hidden={activeTab !== "analysis"}
                    tabIndex={activeTab === "analysis" ? 0 : undefined}
                  >
                    <div className="p-4 sm:p-6">
                      <AnalysisPanel
                        analysis={activeVersion.result.analysis}
                        onAddMissingKeyword={handleAddMissingKeyword}
                      />
                    </div>
                  </div>

                  <div
                    role="tabpanel"
                    aria-labelledby="tab-diff"
                    hidden={activeTab !== "diff"}
                    tabIndex={activeTab === "diff" ? 0 : undefined}
                  >
                    <div className="p-4 sm:p-6">
                      <DiffCompareView
                        originalText={activeVersion.result.original_resume_text}
                        tailoredText={
                          activeVersion.result.customized_resume.plain_text
                        }
                      />
                    </div>
                  </div>

                  <div
                    role="tabpanel"
                    aria-labelledby="tab-cover-letter"
                    hidden={activeTab !== "cover-letter"}
                    tabIndex={activeTab === "cover-letter" ? 0 : undefined}
                  >
                    <div className="p-4 sm:p-6">
                      <CoverLetterPanel
                        coverLetter={activeVersion.coverLetter}
                        isGenerating={isGeneratingCover}
                        onGenerate={handleGenerateCoverLetter}
                      />
                    </div>
                  </div>
                </div>
              </div>
            )}
          </section>
        </div>
      </main>

      <AuthModal
        open={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        onAuthenticated={(user) => {
          setCurrentUser(user);
        }}
      />

      <HistoryDrawer
        open={historyDrawerOpen}
        items={historyItems}
        isLoading={isLoadingHistory}
        onClose={() => setHistoryDrawerOpen(false)}
        onSelect={handleSelectHistory}
        onDelete={handleDeleteHistory}
      />
    </div>
  );
}
