export type CustomizationSection = "summary" | "skills" | "experience" | "projects";
export type ExportFormat = "pdf" | "docx" | "txt";
export type CustomizationTone = "professional" | "concise" | "executive";

export interface FileMetadata {
  filename: string;
  size_bytes: number;
  content_type: string;
  file_extension: string;
  extracted_char_count: number;
}

export interface SkillCategory {
  category: string;
  items: string[];
}

export interface ExperienceItem {
  role: string;
  company: string;
  duration: string;
  location: string;
  bullets: string[];
}

export interface EducationItem {
  degree: string;
  institution: string;
  year: string;
  location?: string;
  details: string;
}

export interface ProjectItem {
  name: string;
  description: string;
  technologies: string[];
  bullets: string[];
}

export interface CustomizedResumeContent {
  full_name: string;
  email?: string;
  phone?: string;
  location?: string;
  portfolio?: string;
  github?: string;
  linkedin?: string;
  contact_info: string;
  summary: string;
  skill_categories?: SkillCategory[];
  skills: string[];
  experience: ExperienceItem[];
  education: EducationItem[];
  projects: ProjectItem[];
  certifications: string[];
  honors_and_awards?: string[];
  volunteer_experience?: string[];
  plain_text: string;
}

export interface ResumeAnalysis {
  match_score: number;
  ats_score: number;
  match_summary: string;
  matched_keywords: string[];
  missing_keywords: string[];
  ats_recommendations: string[];
  change_highlights: string[];
}

export interface CustomizeResumeResponse {
  file_metadata: FileMetadata;
  original_resume_text: string;
  customized_resume: CustomizedResumeContent;
  analysis: ResumeAnalysis;
  model_used: string;
}

export interface CoverLetterResponse {
  subject_line: string;
  cover_letter: string;
  key_talking_points: string[];
  model_used: string;
}

export interface HealthResponse {
  status: string;
  version: string;
  environment: string;
}

export interface TailoredVersion {
  id: string;
  createdAt: string;
  tone: CustomizationTone;
  sections: CustomizationSection[];
  result: CustomizeResumeResponse;
  coverLetter?: CoverLetterResponse;
}

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  created_at: string;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
  user: UserProfile;
}

export interface HistorySummaryItem {
  id: string;
  filename: string;
  job_description_snippet: string;
  tone: string;
  match_score: number;
  ats_score: number;
  created_at: string;
}

export interface HistoryDetailResponse {
  id: string;
  created_at: string;
  tone: CustomizationTone;
  job_description: string;
  result: CustomizeResumeResponse;
}
