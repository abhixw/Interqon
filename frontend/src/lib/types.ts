export type Difficulty = "Easy" | "Medium" | "Hard";
export type Status = "pending" | "completed";
export type Category = "resume" | "technology" | "project" | "cross_tech";
export type Grounding = "resume" | "inferred";

export interface User { id: string; email: string; name: string }

export interface SubjectSummary {
  slug: string; name: string; short_name: string; description: string;
  topic_count: number; completed_count: number; bookmarked_count: number; progress: number;
}
export interface TopicListItem {
  id: number; slug: string; title: string; difficulty: Difficulty; position: number; overview: string;
  question_count: number; status: Status; bookmarked: boolean; last_viewed_at: string | null;
}
export interface SubjectDetail extends SubjectSummary { topics: TopicListItem[] }

export interface ProblemDetails { statement: string; brute: string; optimized: string; algorithm: string; time: string; space: string }
export interface SqlDetails { task: string; output: string }
export interface Question {
  id: number; key: string; kind: "concept" | "problem" | "sql" | "behavioral";
  prompt: string; answer: string; example: string; example_lang: string; difficulty: Difficulty;
  follow_ups: string[]; details: Partial<ProblemDetails & SqlDetails>; bookmarked: boolean;
}
export interface TopicNav { slug: string; title: string; subject_slug: string }
export interface TopicDetail {
  id: number; slug: string; title: string; difficulty: Difficulty; overview: string; explanation: string;
  concepts: string[]; subject: { slug: string; name: string; short_name: string };
  position: number; total: number; questions: Question[]; status: Status; bookmarked: boolean;
  completed_at: string | null; prev: TopicNav | null; next: TopicNav | null;
}
export interface TopicRef {
  id: number; slug: string; title: string; difficulty: Difficulty; subject_slug: string; subject_name: string;
  status: Status; last_viewed_at: string | null;
}

export interface GeneratedQuestion {
  id: string; resume_id: string; run_id: string; category: Category; difficulty: Difficulty; question: string;
  grounding: Grounding; evidence: string; rationale: string; technologies: string[]; follow_ups: string[];
  user_answer: string; answer_follow_ups: string[]; completed: boolean; bookmarked: boolean;
  collection_ids: string[]; created_at: string; resume_filename: string;
}

export interface TechItem { name: string; mentions: number }
export interface ResumeAnalysis {
  summary?: string;
  skills?: Record<string, TechItem[]>;
  experience?: { role: string; organization: string; duration: string; type: string; highlights: string[]; technologies: string[]; evidence: string }[];
  projects?: { name: string; summary: string; highlights: string[]; technologies: string[]; evidence: string }[];
  education?: { degree: string; institution: string; year: string }[];
  achievements?: string[];
  certifications?: { name: string; issuer: string }[];
  dropped_items?: number;
  model?: string;
}
export interface Run { id: string; created_at: string; model: string; params: Record<string, unknown>; question_count: number }
export interface ResumeSummary {
  id: string; filename: string; size_bytes: number; page_count: number; status: "uploaded" | "analyzed";
  created_at: string; question_count: number; completed_count: number; technology_count: number;
}
export interface ResumeDetail extends ResumeSummary {
  analysis: ResumeAnalysis; error: string; text: string; runs: Run[]; llm_configured: boolean;
}

export interface Bookmarks {
  topics: { bookmark_id: number; created_at: string; topic: TopicRef }[];
  questions: { bookmark_id: number; created_at: string; question: Question & { topic_slug: string; topic_title: string; subject_slug: string; subject_name: string } }[];
  generated: { bookmark_id: number; created_at: string; question: GeneratedQuestion }[];
}

export interface Collection { id: string; name: string; description: string; created_at: string; item_count: number; completed_count: number }
export interface CollectionDetail extends Collection { items: GeneratedQuestion[] }

export interface Dashboard {
  totals: {
    topics: number; completed: number; pending: number; bookmarked_topics: number; bookmarked_questions: number;
    bookmarked_generated: number; resumes: number; generated_questions: number; generated_completed: number;
  };
  overall_progress: number;
  subjects: SubjectSummary[];
  recent: TopicRef[];
  continue_learning: TopicRef | null;
  recent_generated: GeneratedQuestion[];
  resumes: ResumeSummary[];
}

export interface SearchHit {
  type: "subject" | "topic" | "question" | "generated"; id: string; title: string; snippet: string;
  subject_slug: string; subject_name: string; topic_slug: string; topic_title: string; difficulty: string;
  status: string; bookmarked: boolean; category: string; grounding: string; resume_id: string;
}
export interface SearchResult { query: string; total: number; hits: SearchHit[] }

export const CATEGORY_LABELS: Record<Category, string> = {
  resume: "Resume-based",
  technology: "Technology",
  project: "Project deep-dive",
  cross_tech: "Cross-technology",
};
