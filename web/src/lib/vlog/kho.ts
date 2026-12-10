import "server-only";
import { promises as fs, createReadStream } from "fs";
import path from "path";
import { execFile } from "child_process";
import { Readable } from "stream";
import type { Tep } from "./kieu";

// Kho lưu của web dựng vlog, cùng cấu trúc với kho.py của thợ xử lý.
// Ba thư mục gốc: "Video gốc" (bạn tải lên bằng app Drive), "Nhạc nền", "Vlog web" (web và thợ tự ghi).
const GOC = "Video gốc", NHAC = "Nhạc nền", WEB = "Vlog web";
const DUOI_VIDEO = /\.(mov|mp4|m4v|mkv)$/i, DUOI_NHAC = /\.(mp3|m4a|wav|aac)$/i;

export type Luong = { status: number; headers: Record<string, string>; body: ReadableStream | null };
export interface Kho {
  dsNguon(nhac?: boolean): Promise<Tep[]>;
  anh(ma: string): Promise<Buffer | null>;
  dungLuong(): Promise<{ dung: number; tong: number } | null>;
  doc(duong: string): Promise<Buffer | null>;
  ghi(duong: string, duLieu: string): Promise<void>;
  lietKe(duong: string): Promise<string[]>;
  xoa(duong: string): Promise<void>;
  luong(duong: string, range: string | null): Promise<Luong | null>;
}

const kieuTep = (ten: string) => (/\.jpe?g$/i.test(ten) ? "image/jpeg" : /\.json$/i.test(ten) ? "application/json" : "video/mp4");

// ---------- Thư mục trên máy (để thử) ----------
class KhoThuMuc implements Kho {
  constructor(private goc: string) {}
  private p(duong: string) {
    const g = path.join(this.goc, WEB), p = path.normalize(path.join(g, duong));
    if (!p.startsWith(g)) throw new Error("đường dẫn ngoài kho");
    return p;
  }
  async dsNguon(nhac = false) {
    const muc = path.join(this.goc, nhac ? NHAC : GOC);
    const ten = await fs.readdir(muc).catch(() => [] as string[]);
    const ds: Tep[] = [];
    for (const t of ten.filter((x) => (nhac ? DUOI_NHAC : DUOI_VIDEO).test(x))) {
      const s = await fs.stat(path.join(muc, t));
      ds.push({ ma: t, ten: t, kich: s.size, luc: s.mtime.toISOString() });
    }
    return ds.sort((a, b) => a.luc.localeCompare(b.luc));
  }
  anh(ma: string) {
    const tep = path.join(this.goc, GOC, path.basename(ma));
    return new Promise<Buffer | null>((xong) => execFile("ffmpeg", ["-v", "error", "-ss", "1", "-i", tep, "-frames:v", "1", "-vf", "scale=320:-2",
      "-q:v", "6", "-f", "image2pipe", "-c:v", "mjpeg", "-"], { encoding: "buffer", maxBuffer: 4 << 20 }, (loi, ra) => xong(loi || !ra.length ? null : ra)));
  }
  async dungLuong() { return null; }
  doc(duong: string) { return fs.readFile(this.p(duong)).catch(() => null); }
  async ghi(duong: string, duLieu: string) {
    const p = this.p(duong);
    await fs.mkdir(path.dirname(p), { recursive: true });
    await fs.writeFile(p + ".tam", duLieu);
    await fs.rename(p + ".tam", p);
  }
  lietKe(duong: string) { return fs.readdir(this.p(duong)).then((x) => x.sort()).catch(() => []); }
  async xoa(duong: string) { await fs.rm(this.p(duong), { recursive: true, force: true }); }
  async luong(duong: string, range: string | null): Promise<Luong | null> {
    const p = this.p(duong);
    const s = await fs.stat(p).catch(() => null);
    if (!s) return null;
    const m = range?.match(/bytes=(\d*)-(\d*)/);
    let a = 0, b = s.size - 1;
    if (m) { if (m[1]) a = Number(m[1]); if (m[2]) b = Math.min(Number(m[2]), b); if (!m[1] && m[2]) { a = s.size - Number(m[2]); b = s.size - 1; } }
    if (a > b || a >= s.size) return { status: 416, headers: { "Content-Range": `bytes */${s.size}` }, body: null };
    const headers: Record<string, string> = { "Content-Type": kieuTep(p), "Accept-Ranges": "bytes", "Content-Length": String(b - a + 1) };
    if (m) headers["Content-Range"] = `bytes ${a}-${b}/${s.size}`;
    return { status: m ? 206 : 200, headers, body: Readable.toWeb(createReadStream(p, { start: a, end: b })) as ReadableStream };
  }
}

// ---------- Google Drive ----------
const API = "https://www.googleapis.com/drive/v3", TAI_LEN = "https://www.googleapis.com/upload/drive/v3";
const LA_MUC = "application/vnd.google-apps.folder";
let the: { ma: string; han: number } | null = null;
const maMuc = new Map<string, string>(), maTep = new Map<string, string>();

class KhoDrive implements Kho {
  private async the() {
    if (the && the.han > Date.now() + 60000) return the.ma;
    const r = await fetch("https://oauth2.googleapis.com/token", { method: "POST", body: new URLSearchParams({
      client_id: process.env.GDRIVE_CLIENT_ID!, client_secret: process.env.GDRIVE_CLIENT_SECRET!,
      refresh_token: process.env.GDRIVE_REFRESH_TOKEN!, grant_type: "refresh_token" }) });
    if (!r.ok) throw new Error("Không lấy được quyền vào Drive. Kiểm tra lại GDRIVE_REFRESH_TOKEN.");
    const j = await r.json();
    the = { ma: j.access_token, han: Date.now() + j.expires_in * 1000 };
    return the.ma;
  }
  private async goi(url: string, init: RequestInit = {}) {
    const r = await fetch(url, { ...init, headers: { ...(init.headers as Record<string, string>), Authorization: `Bearer ${await this.the()}` } });
    if (r.status === 401) the = null;
    return r;
  }
  private async tim(ten: string, cha: string, laMuc: boolean) {
    const q = `name = '${ten.replace(/'/g, "\\'")}' and '${cha}' in parents and trashed = false and mimeType ${laMuc ? "=" : "!="} '${LA_MUC}'`;
    // Nhiều thợ chạy cùng lúc có thể tạo trùng tên: web và thợ cùng chọn bản tạo sớm nhất.
    const r = await this.goi(`${API}/files?${new URLSearchParams({ q, fields: "files(id,createdTime)", pageSize: "20" })}`);
    if (!r.ok) return undefined;
    const ds = (await r.json()).files as { id: string; createdTime: string }[];
    ds.sort((a, b) => a.createdTime.localeCompare(b.createdTime) || a.id.localeCompare(b.id));
    return ds[0]?.id;
  }
  private async thuMuc(duong: string, tao: boolean) {
    const phan = duong.split("/").filter(Boolean);
    let cha = "root";
    for (let i = 0; i < phan.length; i++) {
      const khoa = phan.slice(0, i + 1).join("/");
      let ma = maMuc.get(khoa) ?? (await this.tim(phan[i], cha, true));
      if (!ma) {
        if (!tao) return null;
        const r = await this.goi(`${API}/files?fields=id`, { method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ name: phan[i], parents: [cha], mimeType: LA_MUC }) });
        ma = (await r.json()).id as string;
      }
      maMuc.set(khoa, ma); cha = ma;
    }
    return cha;
  }
  private async tep(duong: string, taoMuc = false) {
    const i = duong.lastIndexOf("/"), muc = `${WEB}/${duong.slice(0, Math.max(i, 0))}`.replace(/\/$/, ""), ten = duong.slice(i + 1);
    const cha = await this.thuMuc(muc, taoMuc);
    let ma = maTep.get(duong);
    if (!ma && cha) { ma = await this.tim(ten, cha, false); if (ma) maTep.set(duong, ma); }
    return { cha, ten, ma };
  }
  async dsNguon(nhac = false) {
    const cha = await this.thuMuc(nhac ? NHAC : GOC, true);
    const ds: Tep[] = [];
    let trang: string | undefined;
    do {
      const r = await this.goi(`${API}/files?${new URLSearchParams({ q: `'${cha}' in parents and trashed = false`, orderBy: "createdTime",
        fields: "nextPageToken,files(id,name,size,createdTime,videoMediaMetadata)", pageSize: "200", ...(trang ? { pageToken: trang } : {}) })}`);
      if (!r.ok) throw new Error(`Drive lỗi ${r.status}`);
      const j = await r.json();
      for (const f of j.files) if ((nhac ? DUOI_NHAC : DUOI_VIDEO).test(f.name)) ds.push({ ma: f.id, ten: f.name, kich: Number(f.size ?? 0), luc: f.createdTime });
      trang = j.nextPageToken;
    } while (trang);
    return ds;
  }
  async anh(ma: string) {
    if (!/^[\w-]+$/.test(ma)) return null;
    const r = await this.goi(`${API}/files/${ma}?fields=thumbnailLink`);
    const lien = r.ok ? ((await r.json()).thumbnailLink as string | undefined) : undefined;
    if (!lien) return null;
    const a = await this.goi(lien.replace(/=s\d+$/, "=s320"));
    return a.ok ? Buffer.from(await a.arrayBuffer()) : null;
  }
  async dungLuong() {
    const r = await this.goi(`${API}/about?fields=storageQuota`);
    if (!r.ok) return null;
    const q = (await r.json()).storageQuota;
    return q.limit ? { dung: Number(q.usage), tong: Number(q.limit) } : null;
  }
  async doc(duong: string) {
    const { ma } = await this.tep(duong);
    if (!ma) return null;
    const r = await this.goi(`${API}/files/${ma}?alt=media`);
    if (r.status === 404) { maTep.delete(duong); return null; }
    return r.ok ? Buffer.from(await r.arrayBuffer()) : null;
  }
  async ghi(duong: string, duLieu: string) {
    const { cha, ten, ma } = await this.tep(duong, true);
    if (ma) { await this.goi(`${TAI_LEN}/files/${ma}?uploadType=media`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: duLieu }); return; }
    const b = "ranh-gioi-vlog";
    const than = `--${b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n${JSON.stringify({ name: ten, parents: [cha] })}\r\n--${b}\r\nContent-Type: application/json\r\n\r\n${duLieu}\r\n--${b}--`;
    const r = await this.goi(`${TAI_LEN}/files?uploadType=multipart&fields=id`, { method: "POST", headers: { "Content-Type": `multipart/related; boundary=${b}` }, body: than });
    if (r.ok) maTep.set(duong, (await r.json()).id);
  }
  async lietKe(duong: string) {
    const cha = await this.thuMuc(`${WEB}/${duong}`.replace(/\/$/, ""), false);
    if (!cha) return [];
    const r = await this.goi(`${API}/files?${new URLSearchParams({ q: `'${cha}' in parents and trashed = false`, fields: "files(name)", pageSize: "1000" })}`);
    return r.ok ? ((await r.json()).files as { name: string }[]).map((f) => f.name).sort() : [];
  }
  async xoa(duong: string) {
    const khoa = `${WEB}/${duong}`.replace(/\/$/, "");
    const ma = await this.thuMuc(khoa, false);
    if (ma) await this.goi(`${API}/files/${ma}`, { method: "DELETE" });      // xoá hẳn, không qua thùng rác
    for (const k of maMuc.keys()) if (k.startsWith(khoa)) maMuc.delete(k);
    for (const k of maTep.keys()) if (k.startsWith(duong)) maTep.delete(k);
  }
  async luong(duong: string, range: string | null): Promise<Luong | null> {
    const { ma } = await this.tep(duong);
    if (!ma) return null;
    const r = await this.goi(`${API}/files/${ma}?alt=media`, range ? { headers: { Range: range } } : {});
    if (r.status === 404) { maTep.delete(duong); return null; }
    const headers: Record<string, string> = { "Content-Type": kieuTep(duong), "Accept-Ranges": "bytes" };
    for (const h of ["content-length", "content-range"]) { const v = r.headers.get(h); if (v) headers[h] = v; }
    return { status: r.status, headers, body: r.body };
  }
}

export const dungDrive = () => !process.env.VLOG_KHO_THU_MUC;
export function moKho(): Kho {
  if (process.env.VLOG_KHO_THU_MUC) return new KhoThuMuc(process.env.VLOG_KHO_THU_MUC);
  if (!process.env.GDRIVE_REFRESH_TOKEN) throw new Error("Web chưa được nối với Google Drive (thiếu GDRIVE_REFRESH_TOKEN).");
  return new KhoDrive();
}
export async function docJson<T>(kho: Kho, duong: string): Promise<T | null> {
  const d = await kho.doc(duong);
  try { return d ? (JSON.parse(d.toString("utf8")) as T) : null; } catch { return null; }
}
export const MA_VIEC = /^[a-f0-9]{16}$/;
