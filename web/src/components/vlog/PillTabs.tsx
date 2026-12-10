// Lucian UX/UI Prompt #039 · MIT License (c) 2026 Seokwoooo · https://lucianlabs.dev/uxui-prompt/#039
// Tab dạng viên: viên đậm co giãn và trượt sang tab được bấm; phím mũi tên trái, phải để chuyển.
"use client";
import { useLayoutEffect, useRef } from "react";

export type PillTab<T extends string> = { id: T; label: string; count?: number };

export default function PillTabs<T extends string>({ items, value, onChange, label }: { items: PillTab<T>[]; value: T; onChange: (id: T) => void; label: string }) {
  const box = useRef<HTMLDivElement>(null), pill = useRef<HTMLSpanElement>(null), first = useRef(true);
  // Đặt viên dưới tab đang chọn; lần đầu không chạy hiệu ứng
  useLayoutEffect(() => {
    const root = box.current, p = pill.current;
    if (!root || !p) return;
    const move = () => {
      const t = root.querySelector<HTMLButtonElement>('[aria-selected="true"]');
      if (!t) return;
      if (first.current) p.style.transition = "none";
      p.style.setProperty("--x", t.offsetLeft + "px");
      p.style.setProperty("--w", t.offsetWidth + "px");
      if (first.current) { void p.offsetWidth; p.style.transition = ""; first.current = false; }
    };
    move();
    const ro = new ResizeObserver(() => { first.current = true; move(); });
    ro.observe(root);
    return () => ro.disconnect();
  }, [value, items]);
  return (
    <div ref={box} className="ux u039-tabs ev" role="tablist" aria-label={label}>
      <span ref={pill} className="u039-pill" aria-hidden="true" />
      {items.map((t, i) => (
        <button key={t.id} type="button" role="tab" className="u039-tab" aria-selected={t.id === value} tabIndex={t.id === value ? 0 : -1}
          onClick={() => onChange(t.id)}
          onKeyDown={(e) => {
            const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
            if (!d) return;
            e.preventDefault();
            const n = items[(i + d + items.length) % items.length];
            onChange(n.id);
            requestAnimationFrame(() => box.current?.querySelector<HTMLButtonElement>(`[data-id="${n.id}"]`)?.focus());
          }} data-id={t.id}>
          {t.label}{t.count ? <span className="n">{t.count}</span> : null}
        </button>
      ))}
    </div>
  );
}
