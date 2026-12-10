"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Check, ChevronRight, Clapperboard, LogOut, RefreshCw } from "lucide-react";
import type { Pha, Tep } from "@/lib/vlog/kieu";
import { cx } from "@/components/ui";

type Nguon = { video: Tep[]; nhac: Tep[]; dung_luong: { dung: number; tong: number } | null; drive: boolean };
type ViecTom = { id: string; tao_luc: number; so_video: number; pha: Pha };
const TEN_PHA: Record<Pha, string> = { phan_tich: "Đang phân tích", cho_duyet: "Chờ bạn duyệt", dung: "Đang dựng", xong: "Đã xong", loi: "Bị lỗi" };
const MAU_PHA: Record<Pha, string> = { phan_tich: "bg-accent", cho_duyet: "bg-warn", dung: "bg-accent", xong: "bg-ok", loi: "bg-danger" };
const gb = (n: number) => (n >= 1e9 ? `${(n / 1e9).toFixed(1)} GB` : `${Math.max(1, Math.round(n / 1e6))} MB`);

export default function ChonVideo() {
  const [nguon, setNguon] = useState<Nguon | null>(null), [viec, setViec] = useState<ViecTom[]>([]);
  const [chon, setChon] = useState<string[]>([]), [ai, setAi] = useState(true), [loi, setLoi] = useState(""), [cho, setCho] = useState(false);

  async function nap() {
    setLoi("");
    const [a, b] = await Promise.all([fetch("/api/vlog/nguon"), fetch("/api/vlog/viec")]);
    const ja = await a.json(), jb = await b.json();
    if (!a.ok) setLoi(ja.loi ?? "Không đọc được kho video."); else setNguon(ja);
    if (b.ok) setViec(jb.viec);
  }
  useEffect(() => { nap(); }, []);

  async function lam() {
    if (!nguon) return;
    setCho(true); setLoi("");
    const video = chon.map((ma) => ({ ma, ten: nguon.video.find((v) => v.ma === ma)!.ten }));
    const r = await fetch("/api/vlog/viec", { method: "POST", body: JSON.stringify({ video, ai_nhin: ai }) });
    const j = await r.json();
    if (r.ok) location.href = `/vlog/${j.id}`; else { setLoi(j.loi ?? "Không tạo được việc."); setCho(false); }
  }
  const tongKich = (nguon?.video ?? []).filter((v) => chon.includes(v.ma)).reduce((s, v) => s + v.kich, 0);

  return (
    <main>
      <header className="mb-5 flex items-center gap-3">
        <span className="grid size-10 place-items-center rounded-2xl bg-brand text-white"><Clapperboard size={20} aria-hidden /></span>
        <h1 className="flex-1 text-xl font-bold">Dựng vlog</h1>
        <button className="vl-nut vuong" aria-label="Tải lại danh sách" onClick={nap}><RefreshCw size={18} aria-hidden /></button>
        <button className="vl-nut vuong" aria-label="Đăng xuất" onClick={async () => { await fetch("/api/vlog/dang-nhap", { method: "DELETE" }); location.href = "/vlog/dang-nhap"; }}><LogOut size={18} aria-hidden /></button>
      </header>
      {loi && <p role="alert" className="mb-4 rounded-xl bg-brand-soft p-3 text-sm text-brand-ink">{loi}</p>}

      {viec.length > 0 && (
        <section className="mb-7">
          <h2 className="mb-2 text-sm font-semibold text-muted">Vlog đang làm</h2>
          <ul className="flex flex-col gap-2">
            {viec.map((v) => (
              <li key={v.id}><Link href={`/vlog/${v.id}`} className="vl-the flex min-h-14 items-center gap-3 px-4">
                <span className={cx("vl-cham", MAU_PHA[v.pha])} />
                <span className="flex-1"><b className="font-semibold">{TEN_PHA[v.pha]}</b><span className="block text-xs text-muted">{v.so_video} video, tạo lúc {new Date(v.tao_luc * 1000).toLocaleString("vi-VN", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit" })}</span></span>
                <ChevronRight size={18} className="text-muted" aria-hidden />
              </Link></li>
            ))}
          </ul>
        </section>
      )}

      <section>
        <div className="mb-2 flex items-end justify-between">
          <h2 className="text-sm font-semibold text-muted">Chọn video để làm vlog</h2>
          {nguon?.dung_luong && <span className="text-xs text-muted">Drive: còn {gb(nguon.dung_luong.tong - nguon.dung_luong.dung)}</span>}
        </div>
        {!nguon && !loi && <ul className="grid grid-cols-2 gap-3">{[0, 1, 2, 3].map((i) => <li key={i} className="vl-the aspect-video animate-pulse" />)}</ul>}
        {nguon && nguon.video.length === 0 && (
          <div className="vl-the p-5 text-sm text-muted">
            <p className="mb-1 font-semibold text-fg">Chưa có video nào.</p>
            <p>Mở app Google Drive trên điện thoại, vào thư mục <b className="text-fg">Video gốc</b>, bấm dấu cộng rồi chọn Tải lên. Tải xong quay lại đây và bấm nút tải lại ở góc trên.</p>
          </div>
        )}
        <ul className="grid grid-cols-2 gap-3">
          {(nguon?.video ?? []).map((v) => {
            const thu = chon.indexOf(v.ma);
            return (
              <li key={v.ma}>
                <button aria-pressed={thu >= 0} onClick={() => setChon(thu >= 0 ? chon.filter((x) => x !== v.ma) : [...chon, v.ma])}
                  className={cx("vl-the block w-full text-left transition", thu >= 0 && "ring-2 ring-brand-ink")}>
                  <span className="relative block aspect-video bg-black">
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img src={`/api/vlog/anh?ma=${encodeURIComponent(v.ma)}`} alt="" loading="lazy" className="relative z-10 size-full object-cover" onError={(e) => { e.currentTarget.style.visibility = "hidden"; }} />
                    <span className="absolute inset-0 -z-0 grid place-items-center px-3 text-center text-xs text-muted" aria-hidden>Drive đang tạo ảnh xem trước</span>
                    <span className={cx("absolute right-2 top-2 z-20 grid size-7 place-items-center rounded-full text-sm font-bold", thu >= 0 ? "bg-brand text-white" : "bg-black/55 ring-1 ring-white/50")}>{thu >= 0 ? thu + 1 : ""}</span>
                  </span>
                  <span className="block px-3 py-2"><span className="block truncate text-sm font-medium">{v.ten}</span><span className="text-xs text-muted">{gb(v.kich)} · {new Date(v.luc).toLocaleDateString("vi-VN")}</span></span>
                </button>
              </li>
            );
          })}
        </ul>
        {nguon && nguon.video.length > 0 && (
          <label className="mt-5 flex min-h-11 items-start gap-3 text-sm">
            <input type="checkbox" className="mt-1 size-5 accent-[var(--color-brand)]" checked={ai} onChange={(e) => setAi(e.target.checked)} />
            <span>Dùng AI (Gemini) cho 6 việc<span className="block text-xs text-muted">Xếp loại cảnh, sửa phụ đề, gợi ý cảnh nên bỏ, tiêu đề, ảnh bìa, chọn nhạc. Khung hình thu nhỏ và lời chép được gửi sang Google. Tắt thì không gửi gì.</span></span>
          </label>
        )}
      </section>

      {chon.length > 0 && (
        <div className="fixed inset-x-0 bottom-0 z-10 border-t border-line bg-bg/95 px-4 pb-[max(env(safe-area-inset-bottom),12px)] pt-3 backdrop-blur">
          <div className="mx-auto flex max-w-[640px] items-center gap-3">
            <span className="flex-1 text-sm"><b>{chon.length} video</b><span className="block text-xs text-muted">{gb(tongKich)}, xếp theo giờ quay</span></span>
            <button className="vl-nut chinh h-12 px-6" disabled={cho} onClick={lam}><Check size={18} aria-hidden />{cho ? "Đang gửi…" : "Làm vlog"}</button>
          </div>
        </div>
      )}
    </main>
  );
}
