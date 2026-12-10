"use client";
import { useState } from "react";
import { Clapperboard } from "lucide-react";

export default function DangNhap() {
  const [tk, setTk] = useState(""), [mk, setMk] = useState(""), [loi, setLoi] = useState(""), [cho, setCho] = useState(false);
  async function gui(e: React.FormEvent) {
    e.preventDefault(); setCho(true); setLoi("");
    const r = await fetch("/api/vlog/dang-nhap", { method: "POST", body: JSON.stringify({ tai_khoan: tk, mat_khau: mk }) });
    if (r.ok) { location.href = "/vlog"; return; }
    setLoi((await r.json().catch(() => ({}))).loi ?? "Không đăng nhập được."); setCho(false);
  }
  const o = "h-12 w-full rounded-xl bg-surface-2 px-4 text-base outline-none ring-1 ring-line focus:ring-brand-ink";
  return (
    <main className="flex min-h-[80dvh] flex-col justify-center">
      <div className="mb-6 flex items-center gap-3">
        <span className="grid size-11 place-items-center rounded-2xl bg-brand text-white"><Clapperboard size={22} aria-hidden /></span>
        <h1 className="text-2xl font-bold">Dựng vlog</h1>
      </div>
      <form onSubmit={gui} className="flex flex-col gap-3">
        <label className="text-sm text-muted" htmlFor="tk">Tài khoản</label>
        <input id="tk" className={o} value={tk} onChange={(e) => setTk(e.target.value)} autoComplete="username" autoCapitalize="none" required />
        <label className="text-sm text-muted" htmlFor="mk">Mật khẩu</label>
        <input id="mk" className={o} type="password" value={mk} onChange={(e) => setMk(e.target.value)} autoComplete="current-password" required />
        {loi && <p role="alert" className="text-sm text-danger">{loi}</p>}
        <button className="vl-nut chinh mt-2 h-12" disabled={cho}>{cho ? "Đang kiểm tra…" : "Đăng nhập"}</button>
      </form>
    </main>
  );
}
