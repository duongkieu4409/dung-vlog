import "server-only";
import { scryptSync, timingSafeEqual } from "crypto";

// Một tài khoản duy nhất, đặt bằng biến môi trường. VLOG_MAT_KHAU_BAM = "<muối hex>:<scrypt hex>" (tạo bằng: node tao-mat-khau.mjs).
// Thử trên máy (không phải production) mà chưa đặt biến: tài khoản "thu", mật khẩu "thu".
const sai = new Map<string, { lan: number; khoaDen: number }>();   // đếm nhập sai theo địa chỉ; trên Vercel chỉ tương đối vì mỗi máy đếm riêng

export function biKhoa(diaChi: string): number {
  const x = sai.get(diaChi);
  return x && x.khoaDen > Date.now() ? Math.ceil((x.khoaDen - Date.now()) / 60000) : 0;
}

export async function kiemTra(diaChi: string, taiKhoan: string, matKhau: string): Promise<boolean> {
  const sanXuat = process.env.NODE_ENV === "production";
  const tk = process.env.VLOG_TAI_KHOAN ?? (sanXuat ? null : "thu");
  const bam = process.env.VLOG_MAT_KHAU_BAM;
  let dung = false;
  if (tk && bam) {
    const [muoi, goc] = bam.split(":");
    const thu = scryptSync(matKhau, Buffer.from(muoi, "hex"), 64);
    const g = Buffer.from(goc ?? "", "hex");
    dung = g.length === thu.length && timingSafeEqual(g, thu) && taiKhoan === tk;
  } else if (tk && !sanXuat) dung = taiKhoan === "thu" && matKhau === "thu";
  if (dung) { sai.delete(diaChi); return true; }
  const x = sai.get(diaChi) ?? { lan: 0, khoaDen: 0 };
  x.lan += 1;
  if (x.lan >= 5) { x.khoaDen = Date.now() + 10 * 60000; x.lan = 0; }
  sai.set(diaChi, x);
  await new Promise((r) => setTimeout(r, 700));     // làm chậm việc dò mật khẩu
  return false;
}
