// Mirrors the FastAPI serializers (api/serializers.py) + seo_agent models.

export type RunLineKind = "muted" | "step" | "tool" | "ok" | "warn" | "err";
export type RunLine = { text: string; kind: RunLineKind };
export type RunTrace = {
  property?: string;
  mode?: string;
  recorded_at?: string;
  lines: RunLine[];
};

export type CitationGap = {
  prompt: string;
  our_url?: string | null;
  winning_competitor?: string | null;
  missing_elements?: string[];
  recommended_action?: string;
  rationale?: string;
};

export type Decision = {
  move_type: string;
  target_url: string;
  target_query: string;
  rationale: string;
  evidence: string[];
  expected_impact: string;
  content_suggestion: string;
  autonomous_action: string;
  citation_gap?: CitationGap | null;
  confidence: number;
  display_label: string;
};

export type LedgerEntry = {
  timestamp: string;
  date: string;
  property: string;
  display_label: string;
  move_type: string;
  target_url: string;
  target_query: string;
  confidence: number;
  action_count: number;
  decided_count: number;
};

export type ActionItem = {
  type: string;
  url?: string;
  status?: string;
  detail?: string;
  timestamp?: string;
  cycle_id?: string;
};

export type PendingItem = { type: string; detail: string };

export type Artifact = {
  key: string;
  label: string;
  lang: string;
  content: string;
};

export type CitationCheck = {
  prompt: string;
  brand_cited: boolean;
  brand_url?: string | null;
  competitors_cited: string[];
  cited_sources: string[];
};

export type CitationChecksResponse = {
  checks: CitationCheck[];
  total: number;
  brand_cited: number;
  gaps: number;
  brand_cited_rate: number;
};

export type Analytics = {
  property: string;
  window_days: number;
  funnel: { impressions: number; clicks: number; sessions: number };
  striking_distance: number;
  decay_pages: number;
  top_landing_pages: {
    path: string;
    sessions: number;
    bounce_rate: number | null;
  }[];
  rankings: { query: string; position: number; impressions: number | null }[];
  source: string;
};

export type Property = {
  property: string;
  money_prompts: string[];
  sense_summary: string;
  last_run: string;
};
