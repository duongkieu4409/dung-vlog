import { NextResponse } from "next/server";
import { biKhoa, kiemTra } from "@/lib/vlog/xac-thuc";
import { HAN_PHIEN, taoPhien, TEN_COOKIE } from "@/lib/vlog/phien";

export async function POST(req: Request) {
  const diaChi = req.headers.get("x-forwarded-for")?.split(",")[0].trim() ?? "may";
  const cho = biKhoa(diaChi);
  if (cho) return NextResponse.json({ loi: `Nhập sai nhiều lần. Thử lại sau ${cho} phút.` }, { status: 429 });
  const b = await req.json().catch(() => ({}));
  if (!(await kiemTra(diaChi, String(b.tai_khoan ?? ""), String(b.mat_khau ?? "")))) return NextResponse.json({ loi: "Sai tài khoản hoặc mật khẩu." }, { status: 401 });
  const phien = await taoPhien();
  if (!phien) return NextResponse.json({ loi: "Web chưa đặt VLOG_BI_MAT." }, { status: 500 });
  const res = NextResponse.json({ ok: true });
  res.cookies.set(TEN_COOKIE, phien, { httpOnly: true, sameSite: "lax", secure: process.env.NODE_ENV === "production", maxAge: HAN_PHIEN, path: "/" });
  return res;
}
export async function DELETE() {
  const res = NextResponse.json({ ok: true });
  res.cookies.delete(TEN_COOKIE);
  return res;
}
