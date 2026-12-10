import type { ReactNode } from "react";

type PanelProps = {
  title?: string;
  meta?: ReactNode;
  children: ReactNode;
  className?: string;
};

export function Panel({ title, meta, children, className = "" }: PanelProps) {
  return (
    <section className={`min-w-0 ${className}`}>
      {title && (
        <header className="mb-2 flex items-baseline justify-between gap-3 px-0.5">
          <h2 className="text-[13px] font-semibold text-ink-soft">{title}</h2>
          {meta && <div className="text-[12px] text-ink-mute">{meta}</div>}
        </header>
      )}
      {children}
    </section>
  );
}
