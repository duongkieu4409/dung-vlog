import { MA_VIEC, moKho } from "@/lib/vlog/kho";

export const maxDuration = 300;
// Phát bản xem thử, ảnh cảnh và vlog thành phẩm từ kho. Trình duyệt không bao giờ cầm khoá Drive.
export async function GET(req: Request) {
  const u = new URL(req.url), viec = u.searchParams.get("viec") ?? "", t = u.searchParams.get("t") ?? "";
  if (!MA_VIEC.test(viec) || !/^(xem|anh|ra)\/[a-z0-9]+\.(mp4|jpg)$/.test(t)) return new Response(null, { status: 400 });
  const l = await moKho().luong(`viec/${viec}/${t}`, req.headers.get("range"));
  if (!l) return new Response(null, { status: 404 });
  const headers = new Headers(l.headers);
  headers.set("Cache-Control", "private, max-age=600");
  if (u.searchParams.get("tai")) headers.set("Content-Disposition", `attachment; filename="vlog-${t.includes("doc") ? "doc-9x16" : "ngang-16x9"}.mp4"`);
  return new Response(l.body, { status: l.status, headers });
}
