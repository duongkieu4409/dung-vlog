import { NextResponse, type NextRequest } from "next/server";
import { phienHopLe, TEN_COOKIE } from "@/lib/vlog/phien";

// Mọi trang /vlog và /api/vlog cần đăng nhập, trừ trang và đường gọi đăng nhập.
export async function middleware(req: NextRequest) {
  const p = req.nextUrl.pathname;
  if (p.startsWith("/vlog/dang-nhap") || p === "/api/vlog/dang-nhap") return NextResponse.next();
  if (await phienHopLe(req.cookies.get(TEN_COOKIE)?.value)) return NextResponse.next();
  if (p.startsWith("/api/")) return NextResponse.json({ loi: "Bạn cần đăng nhập." }, { status: 401 });
  const den = req.nextUrl.clone(); den.pathname = "/vlog/dang-nhap"; den.search = "";
  return NextResponse.redirect(den);
}
export const config = { matcher: ["/vlog/:path*", "/api/vlog/:path*"] };
