"use client";

import { useState } from "react";
import type { Analytics, CitationChecksResponse } from "@/lib/types";
import { Chip, Icon, Panel, SectionLabel } from "./ui";

const TABS = ["Traffic", "SEO", "GEO"] as const;
type Tab = (typeof TABS)[number];

function fmtPath(p: string) {
  const s = p.replace(/^\//, "").replace(/\/$/, "");
  return s.length > 38 ? s.slice(0, 36) + "…" : s || "/";
}

function FunnelCell({
  value,
  label,
  delta,
}: {
  value: number | string;
  label: string;
  delta?: string;
}) {
  return (
    <div className="flex-1 rounded-lg border border-line bg-panel-2/60 px-3 py-3 text-center">
      <p className="font-mono text-[22px] font-semibold leading-none text-fg">
        {value}
      </p>
      <p className="mt-1.5 text-[11px] text-muted">{label}</p>
      {delta ? <p className="mt-0.5 text-[10.5px] text-muted">{delta}</p> : null}
    </div>
  );
}

export function AnalyticsPanel({
  analytics,
  geo,
}: {
  analytics: Analytics | null;
  geo: CitationChecksResponse | null;
}) {
  const [tab, setTab] = useState<Tab>("GEO");

  const gaps = geo?.gaps ?? 0;
  const total = geo?.total ?? 0;
  const ratePct = Math.round((geo?.brand_cited_rate ?? 0) * 100);

  return (
    <Panel
      title="Analytics"
      icon={<Icon.Chart />}
      className="h-full"
      right={
        <div className="flex items-center gap-0.5 rounded-lg border border-line bg-panel-2 p-0.5">
          {TABS.map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`rounded-md px-2.5 py-1 text-[11.5px] font-medium transition-colors ${
                tab === t
                  ? "bg-line-2 text-fg"
                  : "text-muted hover:text-fg/80"
              }`}
            >
              {t}
            </button>
          ))}
        </div>
      }
    >
      {tab === "Traffic" ? (
        <div>
          <SectionLabel>
            How people found you · last {analytics?.window_days ?? 28} days
          </SectionLabel>
          <div className="flex items-stretch gap-2">
            <FunnelCell
              value={analytics?.funnel.impressions ?? "—"}
              label="Saw you in Google"
            />
            <div className="flex items-center text-line-2">→</div>
            <FunnelCell
              value={analytics?.funnel.clicks ?? "—"}
              label="Clicked through"
            />
            <div className="flex items-center text-line-2">→</div>
            <FunnelCell
              value={analytics?.funnel.sessions ?? "—"}
              label="Organic sessions"
            />
          </div>

          <div className="mt-5">
            <SectionLabel>Top landing pages</SectionLabel>
            <div className="space-y-2">
              {(analytics?.top_landing_pages ?? []).map((p) => {
                const max = Math.max(
                  1,
                  ...(analytics?.top_landing_pages ?? []).map((x) => x.sessions),
                );
                return (
                  <div key={p.path} className="flex items-center gap-2">
                    <span className="w-1/2 truncate font-mono text-[11px] text-fg/70">
                      /{fmtPath(p.path)}
                    </span>
                    <div className="h-2 flex-1 overflow-hidden rounded-full bg-panel-2">
                      <div
                        className="h-full rounded-full bg-sky/70"
                        style={{ width: `${(p.sessions / max) * 100}%` }}
                      />
                    </div>
                    <span className="w-6 text-right font-mono text-[11px] text-muted">
                      {p.sessions}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
          <p className="mt-4 text-[10.5px] text-muted">{analytics?.source}</p>
        </div>
      ) : null}

      {tab === "SEO" ? (
        <div>
          <div className="mb-4 flex gap-2">
            <FunnelCell
              value={analytics?.striking_distance ?? "—"}
              label="Striking-distance (page 2)"
            />
            <FunnelCell
              value={analytics?.decay_pages ?? "—"}
              label="Decaying pages"
            />
          </div>
          <SectionLabel>Where you rank</SectionLabel>
          <div className="space-y-1.5">
            {(analytics?.rankings ?? []).map((r) => {
              const tone =
                r.position <= 10 ? "green" : r.position <= 30 ? "amber" : "red";
              return (
                <div
                  key={r.query}
                  className="flex items-center gap-2 rounded-lg border border-line bg-panel-2/50 px-3 py-2"
                >
                  <span className="truncate font-mono text-[12px] text-fg/80">
                    {r.query}
                  </span>
                  {r.impressions ? (
                    <span className="text-[10.5px] text-muted">
                      {r.impressions} impr
                    </span>
                  ) : null}
                  <span className="ml-auto">
                    <Chip tone={tone}>pos {r.position}</Chip>
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      ) : null}

      {tab === "GEO" ? (
        <div>
          <div className="mb-4 flex items-center gap-4 rounded-lg border border-red/20 bg-red/[0.06] px-4 py-3">
            <div className="text-center">
              <p className="font-mono text-[26px] font-bold leading-none text-red">
                {ratePct}%
              </p>
              <p className="mt-1 text-[10.5px] text-muted">brand cited</p>
            </div>
            <div className="text-[12.5px] leading-relaxed text-fg/80">
              You are absent from AI answers for{" "}
              <span className="font-semibold text-fg">
                {gaps}/{total}
              </span>{" "}
              money prompts. AI engines cite competitors, not you.
            </div>
          </div>

          <SectionLabel>Citation gaps · Gemini + Google grounding</SectionLabel>
          <div className="space-y-1.5">
            {(geo?.checks ?? []).map((c) => (
              <div
                key={c.prompt}
                className="flex items-center gap-2 rounded-lg border border-line bg-panel-2/50 px-3 py-2"
              >
                <span className="text-red">
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round"><path d="M18 6 6 18M6 6l12 12" /></svg>
                </span>
                <span className="truncate font-mono text-[12px] text-fg/80">
                  {c.prompt}
                </span>
                <span className="ml-auto flex flex-wrap items-center justify-end gap-1">
                  {c.competitors_cited.length > 0 ? (
                    c.competitors_cited.map((comp) => (
                      <Chip key={comp} tone="muted">
                        {comp}
                      </Chip>
                    ))
                  ) : (
                    <span className="text-[10.5px] text-muted">no citation</span>
                  )}
                </span>
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </Panel>
  );
}
