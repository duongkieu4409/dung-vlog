"use client";
import { use, useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { ArrowDown, ArrowLeft, ArrowUp, Check, Copy, Download, Film, Loader2, Play, Trash2, Undo2 } from "lucide-react";
import PillTabs from "@/components/vlog/PillTabs";
import StepLine from "@/components/vlog/StepLine";
import { cx } from "@/components/ui";
import { daiGiu, giay, LOAI_AI, type Bang, type Canh, type Duyet, type DuyetCanh, type KetQuaAi, type Khay, type Tep, type Tien, type TrangThai, type Video } from "@/lib/vlog/kieu";

type DuLieu = { viec: { so_video: number; ten: string[]; ai_nhin: boolean }; trang_thai: TrangThai; tien: Tien; bang?: Bang | null; duyet?: Duyet | null };
const BUOC = ["Phân tích", "Duyệt", "Dựng", "Xong"];
const TEN_KHAY: Record<Khay, string> = { chinh: "Vào vlog", vang: "Nên xem lại", xam: "Hỏng" };

export default function TrangViec({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [dl, setDl] = useState<DuLieu | null>(null), [loi, setLoi] = useState("");
  const [duyet, setDuyet] = useState<Duyet>({}), [tab, setTab] = useState<Khay>("chinh"), [suaLai, setSuaLai] = useState(false);
  const [dangXem, setDangXem] = useState(""), [nhac, setNhac] = useState<Tep[]>([]), [dangGui, setDangGui] = useState(false);
  const coBang = useRef(false), luu = useRef<ReturnType<typeof setTimeout> | null>(null);
  const tep = (t: string) => `/api/vlog/tep?viec=${id}&t=${t}`;

  const nap = useCallback(async () => {
    const r = await fetch(`/api/vlog/viec/${id}${coBang.current ? "" : "?bang=1"}`);
    const j = await r.json();
    if (!r.ok) { setLoi(j.loi ?? "Không đọc được việc này."); return; }
    setDl((cu) => ({ ...j, bang: j.bang ?? cu?.bang, duyet: j.duyet ?? cu?.duyet }));
    if (j.bang && !coBang.current) { coBang.current = true; setDuyet(j.duyet ?? {}); }
  }, [id]);
  const pha = dl?.trang_thai.pha;
  useEffect(() => { nap(); }, [nap]);
  useEffect(() => {
    if (pha !== "phan_tich" && pha !== "dung") return;
    const t = setInterval(nap, 4000);
    return () => clearInterval(t);
  }, [pha, nap]);
  useEffect(() => { fetch("/api/vlog/nguon").then((r) => r.json()).then((j) => setNhac(j.nhac ?? [])).catch(() => {}); }, []);

  const bang = dl?.bang ?? null;
  useEffect(() => {        // AI đã chọn nhạc và bạn chưa đụng tới ô nhạc: chọn sẵn bài đó
    const t = nhac.find((x) => x.ten === bang?.ai?.nhac);
    if (t && pha === "cho_duyet" && duyet.nhac === undefined) setDuyet((d) => (d.nhac === undefined ? { ...d, nhac: { ma: t.ma, ten: t.ten } } : d));
  }, [nhac, bang, pha, duyet.nhac]);
  const tatCa = useMemo(() => { const m = new Map<string, { v: Video; k: Canh; vi: number }>(); bang?.video.forEach((v, vi) => v.canh.forEach((k) => m.set(`${vi}:${k.id}`, { v, k, vi }))); return m; }, [bang]);
  const thuTu = useMemo(() => { const co = (duyet.thu_tu ?? []).filter((x) => tatCa.has(x)); return [...co, ...[...tatCa.keys()].filter((x) => !co.includes(x))]; }, [duyet.thu_tu, tatCa]);
  const khayCua = (khoa: string) => duyet.canh?.[khoa]?.khay ?? tatCa.get(khoa)!.k.khay;
  const theoKhay = (k: Khay) => thuTu.filter((x) => khayCua(x) === k);
  const tongDai = thuTu.reduce((s, x) => s + daiGiu(tatCa.get(x)!.k, duyet.canh?.[x]), 0);

  function doi(moi: Duyet) {
    setDuyet(moi);
    if (luu.current) clearTimeout(luu.current);
    luu.current = setTimeout(() => { fetch(`/api/vlog/viec/${id}/duyet`, { method: "PUT", body: JSON.stringify(moi) }); }, 800);
  }
  const doiCanh = (khoa: string, d: DuyetCanh) => doi({ ...duyet, canh: { ...duyet.canh, [khoa]: { ...duyet.canh?.[khoa], ...d } } });
  function chuyen(khoa: string, huong: -1 | 1) {
    const chinh = theoKhay("chinh"), i = chinh.indexOf(khoa), j = i + huong;
    if (j < 0 || j >= chinh.length) return;
    const moi = [...thuTu], a = moi.indexOf(khoa), b = moi.indexOf(chinh[j]);
    [moi[a], moi[b]] = [moi[b], moi[a]];
    doi({ ...duyet, thu_tu: moi });
  }
  async function dung() {
    setDangGui(true); setLoi("");
    if (luu.current) clearTimeout(luu.current);
    await fetch(`/api/vlog/viec/${id}/duyet`, { method: "PUT", body: JSON.stringify({ ...duyet, thu_tu: thuTu }) });
    const r = await fetch(`/api/vlog/viec/${id}/dung`, { method: "POST" });
    if (!r.ok) setLoi((await r.json()).loi ?? "Không gọi được máy xử lý.");
    setSuaLai(false); setDangGui(false); await nap();
  }
  async function xoa() {
    if (!confirm("Xoá vlog này cùng bản xem thử? Video gốc trong Drive vẫn còn.")) return;
    await fetch(`/api/vlog/viec/${id}`, { method: "DELETE" });
    location.href = "/vlog";
  }

  const duyetMo = bang && (pha === "cho_duyet" || suaLai);
  const buoc = pha === "phan_tich" ? 0 : duyetMo ? 1 : pha === "dung" ? 2 : pha === "xong" ? 3 : pha === "loi" ? (bang ? 2 : 0) : 0;

  return (
    <main>
      <header className="mb-5 flex items-center gap-2">
        <Link href="/vlog" className="vl-nut vuong" aria-label="Về danh sách"><ArrowLeft size={18} aria-hidden /></Link>
        <h1 className="flex-1 text-lg font-bold">Vlog {dl ? `từ ${dl.viec.so_video} video` : ""}</h1>
        <button className="vl-nut vuong" aria-label="Xoá vlog này" onClick={xoa}><Trash2 size={18} aria-hidden /></button>
      </header>
      <div className="mb-6 flex justify-center"><StepLine steps={BUOC} current={buoc} error={pha === "loi"} busy={pha === "phan_tich" || pha === "dung"} /></div>
      {loi && <p role="alert" className="mb-4 rounded-xl bg-brand-soft p-3 text-sm text-brand-ink">{loi}</p>}
      {!dl && !loi && <div className="vl-the h-40 animate-pulse" />}

      {dl && pha === "loi" && (
        <div className="vl-the p-5 text-sm">
          <p className="mb-1 font-semibold text-danger">Máy xử lý báo lỗi</p>
          <p className="text-muted">{dl.trang_thai.loi ?? "Không rõ nguyên nhân."}</p>
          {bang && <button className="vl-nut mt-4" onClick={() => setSuaLai(true)}><Undo2 size={16} aria-hidden />Về màn hình duyệt</button>}
        </div>
      )}

      {dl && (pha === "phan_tich" || (pha === "dung" && !suaLai)) && (
        <section aria-live="polite">
          <p className="mb-3 text-sm text-muted">{pha === "phan_tich" ? "Mỗi video một máy riêng, chạy cùng lúc. Bạn đóng trang được, lát mở lại." : "Hai khung dựng cùng lúc trên hai máy. Bạn đóng trang được."}</p>
          <ul className="flex flex-col gap-2">
            {(pha === "phan_tich" ? [...dl.viec.ten.map((t, i) => ({ ten: t, khoa: `v${i}` })), ...(dl.viec.ai_nhin ? [{ ten: "5 AI: phụ đề, chọn cảnh, tiêu đề, ảnh bìa, nhạc", khoa: "ai" }] : [])] : [{ ten: "Bản ngang 16:9", khoa: "dung_ngang" }, { ten: "Bản dọc 9:16", khoa: "dung_doc" }]).map((x) => {
              const t = dl.tien[x.khoa], xong = t?.buoc === "xong", hong = t?.buoc === "lỗi";
              return (
                <li key={x.khoa} className="vl-the flex min-h-14 items-center gap-3 px-4">
                  {xong ? <Check size={18} className="text-ok" aria-hidden /> : hong ? <span className="vl-cham bg-danger" /> : <Loader2 size={18} className="animate-spin text-accent" aria-hidden />}
                  <span className="min-w-0 flex-1"><span className="block truncate text-sm font-medium">{x.ten}</span><span className="text-xs text-muted">{t?.buoc ?? (x.khoa === "ai" ? "chạy sau khi phân tích xong" : "chờ máy")}</span></span>
                </li>
              );
            })}
          </ul>
        </section>
      )}

      {dl && pha === "xong" && !suaLai && (
        <section className="flex flex-col gap-5">
          {(dl.trang_thai.ra ?? []).map((k) => (
            <div key={k} className="vl-the">
              <video controls playsInline preload="metadata" src={tep(`ra/${k}.mp4`)} className={cx("w-full bg-black", k === "doc" ? "mx-auto aspect-[9/16] max-h-[70dvh] w-auto" : "aspect-video")} />
              <div className="flex items-center gap-3 p-3">
                <span className="flex-1 text-sm font-semibold">{k === "doc" ? "Bản dọc 9:16" : "Bản ngang 16:9"}{dl.tien[`dung_${k}`]?.dai ? <span className="block text-xs font-normal text-muted">dài {giay(dl.tien[`dung_${k}`].dai!)}</span> : null}</span>
                <a className="vl-nut chinh" href={tep(`ra/${k}.mp4`) + "&tai=1"}><Download size={16} aria-hidden />Tải về</a>
              </div>
            </div>
          ))}
          <div className="vl-the">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={tep("ra/bia.jpg")} alt="Ảnh bìa của vlog" className="aspect-video w-full bg-black object-cover" onError={(e) => { (e.currentTarget.parentElement as HTMLElement).style.display = "none"; }} />
            <div className="flex items-center gap-3 p-3">
              <span className="flex-1 text-sm font-semibold">Ảnh bìa{bang?.ai?.bia?.ly_do ? <span className="block text-xs font-normal text-muted">AI chọn: {bang.ai.bia.ly_do}</span> : null}</span>
              <a className="vl-nut" href={tep("ra/bia.jpg") + "&tai=1"}><Download size={16} aria-hidden />Tải về</a>
            </div>
          </div>
          {bang?.ai && <KhoiAi ai={bang.ai} />}
          <button className="vl-nut" onClick={() => setSuaLai(true)}><Undo2 size={16} aria-hidden />Sửa lại rồi dựng lại</button>
          <p className="text-center text-xs text-muted">Vlog và bản xem thử tự xoá sau 72 giờ. Video gốc trong Drive không bị đụng tới.</p>
        </section>
      )}

      {dl && duyetMo && bang && (
        <section>
          {bang.hong?.length ? <p className="mb-3 rounded-xl bg-brand-soft p-3 text-sm text-brand-ink">{bang.hong.length} video không phân tích được và đã bị bỏ qua.</p> : null}
          <div className="sticky top-0 z-10 -mx-4 mb-4 bg-bg/95 px-4 py-2 backdrop-blur">
            <PillTabs label="Nhóm cảnh" value={tab} onChange={setTab} items={(["chinh", "vang", "xam"] as Khay[]).map((k) => ({ id: k, label: TEN_KHAY[k], count: theoKhay(k).length }))} />
          </div>
          {theoKhay(tab).length === 0 && <p className="vl-the p-5 text-sm text-muted">{tab === "chinh" ? "Chưa có cảnh nào trong vlog. Sang hai nhóm kia để đưa cảnh lên." : "Nhóm này trống."}</p>}
          <ul className="flex flex-col gap-4">
            {theoKhay(tab).map((khoa, n, ds) => {
              const { v, k } = tatCa.get(khoa)!;
              return <TheCanh key={khoa} v={v} k={k} d={duyet.canh?.[khoa] ?? {}} khay={tab} dau={n === 0} cuoi={n === ds.length - 1} tep={tep}
                dangXem={dangXem === khoa} xem={() => setDangXem(dangXem === khoa ? "" : khoa)} doi={(d) => doiCanh(khoa, d)} chuyen={(h) => chuyen(khoa, h)} />;
            })}
          </ul>

          {bang.ai && <KhoiAi ai={bang.ai} />}
          <div className="vl-the mt-6 flex flex-col gap-1 p-4 text-sm">
            <h2 className="mb-1 font-semibold">Tuỳ chọn khi dựng</h2>
            <label className="flex min-h-11 items-center gap-3"><input type="checkbox" className="size-5 accent-[var(--color-brand)]" checked={duyet.phu_de ?? true} onChange={(e) => doi({ ...duyet, phu_de: e.target.checked })} />Phụ đề tiếng Việt</label>
            <label className="flex min-h-11 items-center gap-3"><input type="checkbox" className="size-5 accent-[var(--color-brand)]" checked={duyet.chong_rung ?? true} onChange={(e) => doi({ ...duyet, chong_rung: e.target.checked })} />Chống rung cảnh bị rung</label>
            <label className="flex min-h-11 items-center gap-3 py-1"><input type="checkbox" className="size-5 shrink-0 accent-[var(--color-brand)]" checked={!!duyet.net_cao} onChange={(e) => doi({ ...duyet, net_cao: e.target.checked })} /><span>Chất lượng cao<span className="block text-xs text-muted">File nặng gấp đôi, dựng lâu hơn. Dùng khi muốn lưu kỷ niệm hoặc chiếu tivi.</span></span></label>
            <label className="mt-1 text-muted" htmlFor="nhac">Nhạc nền</label>
            <select id="nhac" className="h-11 rounded-xl bg-surface-2 px-3 ring-1 ring-line" value={duyet.nhac?.ma ?? ""} onChange={(e) => { const t = nhac.find((x) => x.ma === e.target.value); doi({ ...duyet, nhac: t ? { ma: t.ma, ten: t.ten } : null }); }}>
              <option value="">Không dùng nhạc</option>
              {nhac.map((t) => <option key={t.ma} value={t.ma}>{t.ten}</option>)}
            </select>
            {bang.ai?.nhac && duyet.nhac?.ten === bang.ai.nhac && <p className="text-xs text-muted">AI chọn bài này theo tên file. Bạn đổi được.</p>}
            {nhac.length === 0 && <p className="text-xs text-muted">Thư mục Nhạc nền trong Drive đang trống. Tải file mp3 vào đó bằng app Drive thì nhạc hiện ở đây.</p>}
          </div>

          <div className="fixed inset-x-0 bottom-0 z-10 border-t border-line bg-bg/95 px-4 pb-[max(env(safe-area-inset-bottom),12px)] pt-3 backdrop-blur">
            <div className="mx-auto flex max-w-[640px] items-center gap-3">
              <span className="flex-1 text-sm"><b>Vlog dài {giay(tongDai)}</b><span className="block text-xs text-muted">{theoKhay("chinh").length} cảnh, hai bản, khoảng {Math.max(1, Math.round((tongDai / 60) * (duyet.net_cao ? 62 : 27)))} MB mỗi bản</span></span>
              <button className="vl-nut chinh h-12 px-6" disabled={dangGui || tongDai < 1} onClick={dung}><Film size={18} aria-hidden />{dangGui ? "Đang gửi…" : "Dựng vlog"}</button>
            </div>
          </div>
        </section>
      )}
    </main>
  );
}

const TEN_AI: Record<string, string> = { phu_de: "Sửa phụ đề", chon_canh: "Chọn cảnh", tieu_de: "Tiêu đề", anh_bia: "Ảnh bìa", nhac: "Nhạc" };

/** Kết quả của các AI nhỏ: tiêu đề, caption, hashtag (bấm để chép) và mỗi AI đã làm gì. */
function KhoiAi({ ai }: { ai: KetQuaAi }) {
  const [daChep, setDaChep] = useState("");
  const the = (ai.hashtag ?? []).map((h) => `#${h}`).join(" ");
  const chep = (ten: string, chu: string) => { navigator.clipboard?.writeText(chu).then(() => { setDaChep(ten); setTimeout(() => setDaChep(""), 1500); }); };
  const dong = [["Tiêu đề", ai.tieu_de], ["Caption", ai.caption], ["Hashtag", the]].filter((x) => x[1]) as [string, string][];
  if (!dong.length && !Object.keys(ai.viec ?? {}).length) return null;
  return (
    <div className="vl-the mt-6 flex flex-col gap-3 p-4 text-sm">
      <h2 className="font-semibold">AI gợi ý</h2>
      {dong.map(([ten, chu]) => (
        <div key={ten} className="flex items-start gap-3">
          <p className="min-w-0 flex-1"><span className="block text-xs text-muted">{ten}</span>{chu}</p>
          <button className="vl-nut vuong shrink-0" onClick={() => chep(ten, chu)} aria-label={`Chép ${ten.toLowerCase()}`}>{daChep === ten ? <Check size={16} aria-hidden /> : <Copy size={16} aria-hidden />}</button>
        </div>
      ))}
      {ai.viec && <p className="text-xs text-muted">{Object.entries(ai.viec).map(([k, v]) => `${TEN_AI[k] ?? k}: ${v}`).join(" · ")}</p>}
    </div>
  );
}

function TheCanh({ v, k, d, khay, dau, cuoi, tep, dangXem, xem, doi, chuyen }: {
  v: Video; k: Canh; d: DuyetCanh; khay: Khay; dau: boolean; cuoi: boolean; tep: (t: string) => string;
  dangXem: boolean; xem: () => void; doi: (d: DuyetCanh) => void; chuyen: (h: -1 | 1) => void;
}) {
  const o = v.o_anh, hang = o ? Math.max(1, Math.ceil(v.canh.length / o.cot)) : 1;
  const anh = o ? { backgroundImage: `url(${tep(`anh/${v.so}.jpg`)})`, backgroundSize: `${o.cot * 100}% ${hang * 100}%`,
    backgroundPosition: `${o.cot > 1 ? ((k.id % o.cot) / (o.cot - 1)) * 100 : 0}% ${hang > 1 ? (Math.floor(k.id / o.cot) / (hang - 1)) * 100 : 0}%` } : {};
  const giu = daiGiu(k, { ...d, khay });
  const video = useRef<HTMLVideoElement>(null);
  return (
    <li className="vl-the">
      <div className="vl-anh" style={dangXem ? {} : anh}>
        {dangXem ? (
          <video ref={video} src={tep(`xem/${v.so}.mp4`)} autoPlay playsInline controls
            onLoadedMetadata={(e) => { e.currentTarget.currentTime = k.tu; }}
            onTimeUpdate={(e) => { if (e.currentTarget.currentTime >= k.den) e.currentTarget.pause(); }} />
        ) : (
          <>
            <button onClick={xem} aria-label="Xem thử cảnh này" className="absolute inset-0 grid place-items-center"><span className="grid size-14 place-items-center rounded-full bg-black/55 text-white ring-1 ring-white/40"><Play size={24} aria-hidden /></span></button>
          </>
        )}
        <span className="pointer-events-none absolute left-2 top-2 rounded-full bg-black/65 px-2 py-0.5 text-xs">{giay(k.tu)} · {(k.den - k.tu).toFixed(1)} giây{khay === "chinh" && giu < k.den - k.tu - 0.1 ? `, giữ ${giu.toFixed(1)}` : ""}</span>
      </div>
      <div className="flex flex-col gap-2 p-3">
        <p className="text-xs text-muted"><span className="truncate">{v.ten}</span>{k.loai_ai ? ` · ${LOAI_AI[k.loai_ai] ?? k.loai_ai}` : ""}{k.mo_ta ? ` · ${k.mo_ta}` : ""}</p>
        {k.loai === "loi" && (k.ngon_ngu ? <p className="text-sm text-muted">Câu tiếng Nhật, không hiện phụ đề: {k.loi}</p> : (
          <textarea aria-label="Phụ đề của cảnh này" rows={2} className="w-full rounded-xl bg-surface-2 p-3 text-[15px] outline-none ring-1 ring-line focus:ring-brand-ink"
            value={d.loi_sua ?? k.loi_ai ?? k.loi ?? ""} onChange={(e) => doi({ loi_sua: e.target.value })} />
        ))}
        {(k.ly_do || k.ghi_chu.length > 0) && <p className="text-xs text-warn">{[k.ly_do, ...k.ghi_chu].filter(Boolean).join(" · ")}</p>}
        {khay === "chinh" && (k.cat_trong?.length ?? 0) > 0 && (
          <label className="flex min-h-11 items-center gap-3 text-sm"><input type="checkbox" className="size-5 accent-[var(--color-brand)]" checked={!d.bo_cat_trong} onChange={(e) => doi({ bo_cat_trong: !e.target.checked })} />Cắt {k.cat_trong!.length} chỗ: {k.cat_trong!.map((c) => c.ly_do).join(", ")}</label>
        )}
        {khay === "chinh" && k.de_xuat === "rut" && (
          <label className="flex min-h-11 items-center gap-3 text-sm"><input type="checkbox" className="size-5 accent-[var(--color-brand)]" checked={!!d.day_du} onChange={(e) => doi({ day_du: e.target.checked })} />Giữ cả cảnh, không rút ngắn</label>
        )}
        <div className="flex gap-2">
          {khay === "chinh" ? (<>
            <button className="vl-nut vuong" disabled={dau} onClick={() => chuyen(-1)} aria-label="Đưa cảnh lên trước"><ArrowUp size={18} aria-hidden /></button>
            <button className="vl-nut vuong" disabled={cuoi} onClick={() => chuyen(1)} aria-label="Đưa cảnh ra sau"><ArrowDown size={18} aria-hidden /></button>
            <button className="vl-nut flex-1" onClick={() => doi({ khay: "vang" })}>Bỏ khỏi vlog</button>
          </>) : <button className="vl-nut chinh flex-1" onClick={() => doi({ khay: "chinh" })}><ArrowUp size={16} aria-hidden />Đưa vào vlog</button>}
        </div>
      </div>
    </li>
  );
}
