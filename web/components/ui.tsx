import type { ReactNode } from "react";

export function StatusDot({
  tone = "green",
  pulse = true,
}: {
  tone?: "green" | "amber" | "red" | "muted";
  pulse?: boolean;
}) {
  const color =
    tone === "green"
      ? "bg-green"
      : tone === "amber"
        ? "bg-amber"
        : tone === "red"
          ? "bg-red"
          : "bg-muted";
  return (
    <span
      className={`inline-block h-1.5 w-1.5 rounded-full ${color} ${pulse ? "dot-pulse" : ""}`}
    />
  );
}

export function Panel({
  title,
  icon,
  dot = "green",
  right,
  children,
  className = "",
  bodyClass = "",
}: {
  title: string;
  icon?: ReactNode;
  dot?: "green" | "amber" | "red" | "muted" | "none";
  right?: ReactNode;
  children: ReactNode;
  className?: string;
  bodyClass?: string;
}) {
  return (
    <section
      className={`flex flex-col overflow-hidden rounded-xl border border-line bg-panel ${className}`}
    >
      <header className="flex h-11 shrink-0 items-center gap-2 border-b border-line px-4">
        {icon ? <span className="text-muted">{icon}</span> : null}
        <h2 className="text-[13px] font-medium tracking-tight text-fg/90">
          {title}
        </h2>
        {dot !== "none" ? <StatusDot tone={dot} /> : null}
        {right ? <div className="ml-auto flex items-center">{right}</div> : null}
      </header>
      <div className={`min-h-0 flex-1 overflow-y-auto p-4 ${bodyClass}`}>
        {children}
      </div>
    </section>
  );
}

export function Chip({
  children,
  tone = "muted",
}: {
  children: ReactNode;
  tone?: "muted" | "amber" | "green" | "red" | "sky" | "violet";
}) {
  const tones: Record<string, string> = {
    muted: "bg-line-2/60 text-muted",
    amber: "bg-amber/10 text-amber",
    green: "bg-green/10 text-green",
    red: "bg-red/10 text-red",
    sky: "bg-sky/10 text-sky",
    violet: "bg-violet/10 text-violet",
  };
  return (
    <span
      className={`inline-flex items-center rounded-md px-1.5 py-0.5 text-[10.5px] font-medium ${tones[tone]}`}
    >
      {children}
    </span>
  );
}

export function SectionLabel({ children }: { children: ReactNode }) {
  return (
    <p className="mb-2 text-[10.5px] font-semibold uppercase tracking-wider text-muted">
      {children}
    </p>
  );
}

// Tiny inline icons (line style) so we don't pull an icon dependency.
export const Icon = {
  Building: () => (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><rect x="4" y="3" width="16" height="18" rx="1" /><path d="M9 8h.01M15 8h.01M9 12h.01M15 12h.01M9 16h6" /></svg>
  ),
  Chart: () => (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d="M3 3v18h18" /><rect x="7" y="11" width="3" height="6" /><rect x="13" y="7" width="3" height="10" /></svg>
  ),
  Feed: () => (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d="M4 11a9 9 0 0 1 9 9M4 4a16 16 0 0 1 16 16" /><circle cx="5" cy="19" r="1.5" /></svg>
  ),
  Terminal: () => (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="4" width="18" height="16" rx="2" /><path d="m7 9 3 3-3 3M13 15h4" /></svg>
  ),
};
