"use client";

import { useEffect, useRef, useState } from "react";
import type { RunLine, RunLineKind, RunTrace } from "@/lib/types";

const KIND_CLASS: Record<RunLineKind, string> = {
  muted: "text-muted",
  step: "text-fg font-medium",
  tool: "text-sky",
  ok: "text-green",
  warn: "text-amber",
  err: "text-red",
};

export function RunConsole({ trace }: { trace: RunTrace | null }) {
  const lines: RunLine[] = trace?.lines ?? [];
  const [shown, setShown] = useState(0);
  const scrollerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (shown >= lines.length) return;
    const t = setTimeout(() => setShown((n) => n + 1), shown === 0 ? 120 : 230);
    return () => clearTimeout(t);
  }, [shown, lines.length]);

  useEffect(() => {
    const el = scrollerRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [shown]);

  const done = shown >= lines.length;

  return (
    <section className="overflow-hidden rounded-xl border border-line bg-[#0a0c10]">
      <div className="flex h-9 items-center gap-2 border-b border-line px-3.5">
        <span className="h-2.5 w-2.5 rounded-full bg-[#ff5f57]" />
        <span className="h-2.5 w-2.5 rounded-full bg-[#febc2e]" />
        <span className="h-2.5 w-2.5 rounded-full bg-[#28c840]" />
        <span className="ml-2 font-mono text-[11px] text-muted">
          sivon-agent · weekly cycle{trace?.mode ? ` · ${trace.mode}` : ""}
        </span>
        <span className="ml-auto flex items-center gap-1.5 text-[11px] text-muted">
          <span
            className={`h-1.5 w-1.5 rounded-full ${done ? "bg-green" : "bg-amber dot-pulse"}`}
          />
          {done ? "idle" : "running"}
        </span>
      </div>

      <div
        ref={scrollerRef}
        className="h-[164px] overflow-y-auto px-4 py-3 font-mono text-[12.5px] leading-[1.7]"
      >
        {lines.slice(0, shown).map((line, i) => (
          <div key={i} className={`line-in ${KIND_CLASS[line.kind]}`}>
            {line.text}
            {i === shown - 1 && !done ? (
              <span className="cursor-blink ml-0.5 text-fg">▋</span>
            ) : null}
          </div>
        ))}
        {done ? <span className="cursor-blink text-fg">▋</span> : null}
        {lines.length === 0 ? (
          <div className="text-muted">No run trace available.</div>
        ) : null}
      </div>
    </section>
  );
}
