import { StatusDot } from "./ui";

function hostOf(property: string) {
  return property
    .replace(/^sc-domain:/, "")
    .replace(/^https?:\/\//, "")
    .replace(/\/$/, "");
}

export function TopBar({ property }: { property: string }) {
  return (
    <header className="sticky top-0 z-10 border-b border-line bg-base/85 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-[1640px] items-center gap-3 px-4">
        <div className="flex items-center gap-2.5">
          <div className="grid h-7 w-7 place-items-center rounded-lg bg-gradient-to-br from-violet/30 to-sky/20 text-base">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#cbd2dd" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><rect x="4" y="7" width="16" height="12" rx="3" /><circle cx="9" cy="13" r="1.3" fill="#cbd2dd" stroke="none" /><circle cx="15" cy="13" r="1.3" fill="#cbd2dd" stroke="none" /><path d="M12 7V4M9 19v1M15 19v1" /></svg>
          </div>
          <span className="text-[15px] font-semibold tracking-tight">
            Sivon HQ
          </span>
        </div>

        <span className="text-line-2">›</span>

        <div className="flex items-center gap-2 text-[13px] text-muted">
          <span className="text-fg/80">Growth Terminal</span>
          <span className="text-line-2">•</span>
          <span className="font-mono text-[12px]">{hostOf(property)}</span>
        </div>

        <div className="ml-2 hidden items-center gap-1.5 rounded-full border border-line bg-panel px-2.5 py-1 sm:flex">
          <StatusDot tone="green" />
          <span className="text-[11px] text-muted">Running weekly</span>
        </div>

        <div className="ml-auto flex items-center gap-2">
          <div className="flex items-center gap-2 rounded-full border border-line bg-panel py-1 pl-1 pr-2.5">
            <span className="grid h-6 w-6 place-items-center rounded-full bg-line-2 text-[10px] font-semibold text-fg/80">
              NB
            </span>
            <span className="hidden text-[12px] text-fg/80 sm:inline">
              Nishil
            </span>
          </div>
        </div>
      </div>
    </header>
  );
}
