export type Route = "ADOPTED" | "DRAFT";

export interface Sector {
  id: number;
  code: string;
  name: string;
  description?: string;
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  organization: string;
  role: "USER" | "EDITOR" | "ADMIN";
  plan: "FREE" | "PRO" | "CORPORATE";
  plan_until: string | null;
  sectors: Sector[];
  sector_limit: number;
  can_read_detailed: boolean;
  telegram_id?: number | null;
  telegram_username?: string;
  notify_telegram?: boolean;
}

export interface DocumentCard {
  id: number;
  route: Route;
  kind: string;
  number: string;
  title: string;
  authority: string;
  url: string;
  doc_date: string | null;
  discussion_end: string | null;
  sectors: Sector[];
  headline: string;
  excerpt: string;
}

export interface ShortSummary {
  headline: string;
  status_line: string;
  answers: { question: string; answer: string }[];
}

export interface Section {
  key: string;
  title: string;
  paragraphs: string[];
}

export interface Detailed {
  passport: Record<string, string>;
  sections: Section[];
}

export interface DocumentDetail extends DocumentCard {
  effective_text: string;
  discussion_start: string | null;
  scope_read: string;
  short: ShortSummary | null;
  telegram_text: string;
  detailed: Detailed | null;
  detailed_locked: boolean;
  summary_id: number | null;
  approved_at: string | null;
  ai_generated: boolean;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface Source {
  n: number;
  document_id: number;
  title: string;
  kind: string;
  number: string;
  route: Route;
  date: string | null;
  label: string;
  url: string;
  excerpt: string;
}

export interface AskResult {
  id: number;
  answer: string;
  found: boolean;
  sources: Source[];
  remaining_today: number;
}

export interface Issue {
  level: "error" | "warning";
  field: string;
  message: string;
}

export interface SummaryAdmin {
  id: number;
  document_id: number;
  version: number;
  status: "DRAFT" | "APPROVED" | "REJECTED" | "SUPERSEDED";
  detailed: Detailed;
  short: ShortSummary;
  telegram_text: string;
  issues: Issue[];
  model: string;
  ai_generated: boolean;
  notes: string;
  approved_at: string | null;
  created_at: string;
}

export interface AdminDocument {
  id: number;
  source: string;
  external_id: string;
  route: Route;
  status: string;
  kind: string;
  number: string;
  title: string;
  authority: string;
  url: string;
  doc_date: string | null;
  discussion_end: string | null;
  effective_text: string;
  scope_read: string;
  error: string;
  sectors: Sector[];
  created_at: string;
  text_length: number;
}

export interface QueueItem {
  summary_id: number;
  document_id: number;
  route: Route;
  number: string;
  title: string;
  headline: string;
  errors: number;
  warnings: number;
  created_at: string;
}
