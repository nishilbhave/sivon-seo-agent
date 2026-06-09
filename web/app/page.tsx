import { AgentFeed } from "@/components/AgentFeed";
import { AnalyticsPanel } from "@/components/AnalyticsPanel";
import { PropertyPanel } from "@/components/PropertyPanel";
import { RunConsole } from "@/components/RunConsole";
import { TopBar } from "@/components/TopBar";
import { Chip } from "@/components/ui";
import {
  getActions,
  getAnalytics,
  getArtifacts,
  getCitationChecks,
  getDecision,
  getLedger,
  getProperty,
  getRunTrace,
} from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function Page() {
  const [
    property,
    decisionRes,
    actions,
    artifactsRes,
    geo,
    analytics,
    trace,
    ledger,
  ] = await Promise.all([
    getProperty(),
    getDecision(),
    getActions(),
    getArtifacts(),
    getCitationChecks(),
    getAnalytics(),
    getRunTrace(),
    getLedger(),
  ]);

  const propertyUrl = property?.property ?? "https://maketocreate.com/";
  const backendDown =
    !property && !decisionRes && !analytics && !geo && !trace;

  return (
    <div className="min-h-screen">
      <TopBar property={propertyUrl} />

      <main className="mx-auto max-w-[1640px] space-y-4 px-4 py-5">
        {backendDown ? (
          <div className="rounded-lg border border-amber/30 bg-amber/[0.06] px-4 py-3 text-[13px] text-amber">
            Backend not reachable. Start it with{" "}
            <code className="font-mono text-[12px]">
              uvicorn api.main:app --port 8000
            </code>{" "}
            (or set <code className="font-mono text-[12px]">API_BASE</code>).
          </div>
        ) : null}

        <RunConsole trace={trace} />

        <div className="grid grid-cols-1 gap-4 lg:h-[640px] lg:grid-cols-12">
          <div className="lg:col-span-3 lg:h-full">
            <PropertyPanel
              property={property}
              artifacts={artifactsRes?.artifacts ?? []}
            />
          </div>
          <div className="lg:col-span-5 lg:h-full">
            <AnalyticsPanel analytics={analytics} geo={geo} />
          </div>
          <div className="lg:col-span-4 lg:h-full">
            <AgentFeed
              decision={decisionRes?.decision ?? null}
              executed={actions?.executed ?? []}
              pending={actions?.pending_approval ?? []}
            />
          </div>
        </div>

        {/* Recent ledger — the compounding story, with same-day duplicates collapsed */}
        {ledger?.entries?.length ? (
          <section className="rounded-xl border border-line bg-panel p-4">
            <div className="mb-3 flex items-center gap-2">
              <h2 className="text-[13px] font-medium text-fg/90">
                Recent ledger
              </h2>
              <span className="text-[11px] text-muted">
                cross-cycle memory · {ledger.total} moves
              </span>
            </div>
            <div className="space-y-1">
              {ledger.entries.slice(0, 6).map((e) => (
                <div
                  key={e.timestamp}
                  className="flex items-center gap-3 rounded-lg px-2 py-1.5 text-[12.5px] hover:bg-panel-2/50"
                >
                  <span className="w-20 shrink-0 font-mono text-[11px] text-muted">
                    {e.date}
                  </span>
                  <span className="text-fg/80">{e.display_label}</span>
                  {e.decided_count > 1 ? (
                    <Chip tone="muted">decided ×{e.decided_count}</Chip>
                  ) : null}
                  <span className="ml-auto text-[11px] text-muted">
                    {e.action_count} action{e.action_count === 1 ? "" : "s"}
                  </span>
                </div>
              ))}
            </div>
          </section>
        ) : null}

        <footer className="pb-6 pt-2 text-center text-[11px] text-muted">
          Sivon HQ · Gemini + ADK + MCP · every panel backed by live agent data
        </footer>
      </main>
    </div>
  );
}
