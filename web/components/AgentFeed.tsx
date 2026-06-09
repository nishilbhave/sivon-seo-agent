import type { ActionItem, Decision, PendingItem } from "@/lib/types";
import { Chip, Icon, Panel, SectionLabel } from "./ui";

function ConfidenceBar({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  const tone = pct >= 60 ? "green" : pct >= 35 ? "amber" : "red";
  const bar =
    tone === "green" ? "bg-green" : tone === "amber" ? "bg-amber" : "bg-red";
  const text =
    tone === "green" ? "text-green" : tone === "amber" ? "text-amber" : "text-red";
  return (
    <div className="flex items-center gap-2">
      <div className="h-1.5 w-16 overflow-hidden rounded-full bg-panel-2">
        <div className={`h-full rounded-full ${bar}`} style={{ width: `${pct}%` }} />
      </div>
      <span className={`font-mono text-[11px] ${text}`}>{pct}%</span>
    </div>
  );
}

function statusTone(status?: string) {
  if (status === "success") return "green";
  if (status === "error") return "red";
  return "amber"; // dry_run
}

export function AgentFeed({
  decision,
  executed,
  pending,
}: {
  decision: Decision | null;
  executed: ActionItem[];
  pending: PendingItem[];
}) {
  return (
    <Panel
      title="Growth Agent"
      icon={<Icon.Feed />}
      className="h-full"
      right={<Chip tone="green">1 move ready</Chip>}
    >
      {decision ? (
        <>
          {/* Decision card */}
          <div className="rounded-xl border border-line bg-panel-2/60 p-3.5">
            <div className="mb-2 flex items-center justify-between gap-2">
              <span className="text-[10.5px] font-semibold uppercase tracking-wider text-violet">
                Highest-ROI move
              </span>
              <ConfidenceBar value={decision.confidence} />
            </div>
            <p className="text-[14px] font-semibold leading-snug text-fg">
              {decision.display_label}
            </p>
            <div className="mt-2 flex flex-wrap items-center gap-1.5">
              {decision.target_query ? (
                <Chip tone="sky">{decision.target_query}</Chip>
              ) : null}
            </div>
            {decision.target_url ? (
              <p className="mt-2 truncate font-mono text-[11px] text-muted">
                {decision.target_url}
              </p>
            ) : null}

            <p className="mt-3 text-[12.5px] leading-relaxed text-fg/75">
              {decision.rationale}
            </p>

            {decision.evidence?.length > 0 ? (
              <ul className="mt-3 space-y-1">
                {decision.evidence.map((e, i) => (
                  <li
                    key={i}
                    className="flex gap-2 text-[12px] leading-snug text-muted"
                  >
                    <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-line-2" />
                    {e}
                  </li>
                ))}
              </ul>
            ) : null}
          </div>

          {/* Autonomous actions */}
          <div className="mt-4">
            <SectionLabel>Autonomous · executed</SectionLabel>
            <div className="space-y-1.5">
              {executed.length === 0 ? (
                <p className="text-[12px] text-muted">None this cycle.</p>
              ) : (
                executed.map((a, i) => (
                  <div
                    key={i}
                    className="flex items-center gap-2 rounded-lg border border-line bg-panel-2/50 px-3 py-2"
                  >
                    <span className="text-green">
                      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round"><path d="m20 6-11 11-5-5" /></svg>
                    </span>
                    <span className="font-mono text-[11.5px] text-fg/85">
                      {a.type}
                    </span>
                    <span className="ml-auto">
                      <Chip tone={statusTone(a.status)}>{a.status}</Chip>
                    </span>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Gated content move */}
          <div className="mt-4">
            <SectionLabel>Pending your approval</SectionLabel>
            {pending.length === 0 ? (
              <p className="text-[12px] text-muted">Nothing pending.</p>
            ) : (
              pending.map((p, i) => (
                <div
                  key={i}
                  className="rounded-lg border border-amber/25 bg-amber/[0.05] p-3"
                >
                  <div className="mb-2 flex items-center gap-2">
                    <Chip tone="amber">Gated · content</Chip>
                    <button
                      disabled
                      title="Human-gated in v1 — the slop firewall. One-click approve ships in Sivon HQ."
                      className="ml-auto inline-flex cursor-not-allowed items-center gap-1.5 rounded-md border border-line-2 bg-panel px-2.5 py-1 text-[11px] font-medium text-muted"
                    >
                      <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><rect x="5" y="11" width="14" height="10" rx="2" /><path d="M8 11V7a4 4 0 0 1 8 0v4" /></svg>
                      Approve
                    </button>
                  </div>
                  <p className="text-[12px] leading-relaxed text-fg/70">
                    {p.detail}
                  </p>
                </div>
              ))
            )}
          </div>
        </>
      ) : (
        <p className="text-[12.5px] text-muted">No decision this cycle.</p>
      )}
    </Panel>
  );
}
