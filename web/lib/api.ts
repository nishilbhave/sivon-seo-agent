import "server-only";

import type {
  Analytics,
  Artifact,
  ActionItem,
  CitationChecksResponse,
  Decision,
  LedgerEntry,
  PendingItem,
  Property,
  RunTrace,
} from "./types";

// Server-side only. The dashboard fetches everything in the page (a Server
// Component) and passes serializable data to client panels — so the backend
// URL never reaches the browser and there are no CORS hops on the read path.
const API_BASE =
  process.env.API_BASE ??
  process.env.NEXT_PUBLIC_API_BASE ??
  "http://localhost:8000";

async function get<T>(path: string): Promise<T | null> {
  try {
    const res = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}

export const getProperty = () => get<Property>("/api/property");
export const getDecision = () =>
  get<{ timestamp: string; decision: Decision | null }>("/api/decision/latest");
export const getLedger = () =>
  get<{ entries: LedgerEntry[]; total: number }>("/api/ledger?limit=12");
export const getActions = () =>
  get<{ executed: ActionItem[]; pending_approval: PendingItem[] }>(
    "/api/actions/latest",
  );
export const getArtifacts = () =>
  get<{ cycle_id: string | null; artifacts: Artifact[] }>(
    "/api/artifacts/latest",
  );
export const getCitationChecks = () =>
  get<CitationChecksResponse>("/api/citation-checks");
export const getAnalytics = () => get<Analytics>("/api/analytics");
export const getRunTrace = () => get<RunTrace>("/api/run-trace");
