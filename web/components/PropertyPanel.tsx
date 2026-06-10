import type { Artifact, LedgerEntry, Property } from "@/lib/types";
import { CopyButton } from "./CopyButton";
import { Chip, Icon, Panel, SectionLabel } from "./ui";

function hostOf(property: string) {
  return property
    .replace(/^sc-domain:/, "")
    .replace(/^https?:\/\//, "")
    .replace(/\/$/, "");
}

export function PropertyPanel({
  property,
  artifacts,
  ledger,
}: {
  property: Property | null;
  artifacts: Artifact[];
  ledger: { entries: LedgerEntry[]; total: number } | null;
}) {
  const prompts = property?.money_prompts ?? [];
  const ledgerEntries = ledger?.entries ?? [];

  return (
    <Panel title="Property" icon={<Icon.Building />} className="h-full">
      <div className="mb-4 flex items-center gap-2.5">
        <div className="grid h-8 w-8 place-items-center rounded-lg border border-line bg-panel-2 text-[13px] font-bold text-fg/80">
          {hostOf(property?.property ?? "·").charAt(0).toUpperCase()}
        </div>
        <div className="min-w-0">
          <p className="truncate text-[13.5px] font-semibold">
            {hostOf(property?.property ?? "—")}
          </p>
          <p className="text-[11px] text-muted">Brand Blueprint</p>
        </div>
      </div>

      <p className="mb-5 text-[12.5px] leading-relaxed text-muted">
        Sivon senses Google&apos;s data plane weekly, decides the single
        highest-ROI move, and ships the safe, structural parts itself — the rest
        waits behind a human gate.
      </p>

      {prompts.length > 0 ? (
        <div className="mb-5">
          <SectionLabel>Money prompts ({prompts.length})</SectionLabel>
          <div className="flex flex-wrap gap-1.5">
            {prompts.map((p) => (
              <Chip key={p} tone="sky">
                {p}
              </Chip>
            ))}
          </div>
        </div>
      ) : null}

      <SectionLabel>Artifacts · paste-ready</SectionLabel>
      <div className="space-y-2">
        {artifacts.length === 0 ? (
          <p className="text-[12px] text-muted">No artifacts this cycle.</p>
        ) : (
          artifacts.map((a) => (
            <div
              key={a.key}
              className="rounded-lg border border-line bg-panel-2/60 p-3"
            >
              <div className="flex items-center gap-2">
                <span className="text-[12.5px] font-medium text-fg/90">
                  {a.label}
                </span>
                <Chip tone="violet">{a.lang}</Chip>
                <span className="ml-auto">
                  <CopyButton text={a.content} />
                </span>
              </div>
              <pre className="mt-2 max-h-[72px] overflow-hidden rounded-md border border-line bg-[#0a0c10] p-2 font-mono text-[10px] leading-relaxed text-fg/55">
                {a.content}
              </pre>
            </div>
          ))
        )}
      </div>

      {/* Recent ledger — the compounding story, with same-day duplicates collapsed */}
      {ledgerEntries.length > 0 ? (
        <div className="mt-5">
          <SectionLabel>Recent ledger · {ledger?.total ?? 0} moves</SectionLabel>
          <div className="space-y-1">
            {ledgerEntries.slice(0, 6).map((e) => (
              <div
                key={e.timestamp}
                className="flex items-center gap-2 rounded-lg px-2 py-1.5 text-[12px] hover:bg-panel-2/50"
              >
                <span className="w-[68px] shrink-0 font-mono text-[10.5px] text-muted">
                  {e.date}
                </span>
                <span className="truncate text-fg/80">{e.display_label}</span>
                {e.decided_count > 1 ? (
                  <Chip tone="muted">×{e.decided_count}</Chip>
                ) : null}
                <span className="ml-auto shrink-0 text-[10.5px] text-muted">
                  {e.action_count} act{e.action_count === 1 ? "" : "s"}
                </span>
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </Panel>
  );
}
