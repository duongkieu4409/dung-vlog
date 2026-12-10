// Lucian UX/UI Prompt #042 · MIT License (c) 2026 Seokwoooo · https://lucianlabs.dev/uxui-prompt/#042
// Thanh các bước: đường tiến độ chạy dần tới bước hiện tại, bước xong đổi thành dấu tích.
"use client";
import { cx } from "../ui";

export default function StepLine({ steps, current, error, busy }: { steps: string[]; current: number; error?: boolean; busy?: boolean }) {
  const p = Math.min(1, Math.max(0, current / (steps.length - 1)));
  return (
    <ol className="ux u042-steps w-full max-w-[380px]" aria-label="Các bước làm video">
      <li className="u042-line" aria-hidden="true"><i style={{ ["--p" as string]: p.toFixed(3) }} /></li>
      {steps.map((n, k) => (
        <li key={n} className={cx("u042-st", k < current && "done", k === current && (error ? "err" : "cur"))}>
          <span className="u042-dot" aria-current={k === current ? "step" : undefined}
            aria-label={`Bước ${k + 1}, ${n}${k < current ? ", xong" : k === current ? (error ? ", bị lỗi" : ", bước hiện tại") : ""}`}>
            <span>{k + 1}</span><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 8.4l3 3 6-6.4" /></svg>
          </span>
          <small>{n}{k === current && busy ? "…" : ""}{k === current && error ? " (lỗi)" : ""}</small>
        </li>
      ))}
    </ol>
  );
}
