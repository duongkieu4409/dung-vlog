// Phiên đăng nhập: cookie "<hạn>.<chữ ký HMAC>". Chạy được cả ở middleware (Edge) lẫn hàm Node.
// Khi ghép vào web Edit Video: bỏ file này và xac-thuc.ts, dùng phiên Supabase sẵn có.
export const TEN_COOKIE = "vlog_phien";
export const HAN_PHIEN = 7 * 24 * 3600;

export function biMat(): string | null {
  if (process.env.VLOG_BI_MAT) return process.env.VLOG_BI_MAT;
  return process.env.NODE_ENV === "production" ? null : "chi-dung-khi-thu-tren-may";
}

async function ky(noiDung: string, khoa: string) {
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(khoa), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const b = new Uint8Array(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(noiDung)));
  return Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");
}

export async function taoPhien(): Promise<string | null> {
  const khoa = biMat();
  if (!khoa) return null;
  const han = String(Math.floor(Date.now() / 1000) + HAN_PHIEN);
  return `${han}.${await ky(han, khoa)}`;
}

export async function phienHopLe(cookie: string | undefined): Promise<boolean> {
  const khoa = biMat();
  if (!khoa || !cookie) return false;
  const [han, chuKy] = cookie.split(".");
  if (!han || !chuKy || Number(han) < Date.now() / 1000) return false;
  const dung = await ky(han, khoa);
  if (dung.length !== chuKy.length) return false;
  let khac = 0;
  for (let i = 0; i < dung.length; i++) khac |= dung.charCodeAt(i) ^ chuKy.charCodeAt(i);
  return khac === 0;
}
