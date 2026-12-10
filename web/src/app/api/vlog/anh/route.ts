import { moKho } from "@/lib/vlog/kho";

export async function GET(req: Request) {
  const ma = new URL(req.url).searchParams.get("ma") ?? "";
  const a = await moKho().anh(ma).catch(() => null);
  if (!a) return new Response(null, { status: 404 });
  return new Response(new Uint8Array(a), { headers: { "Content-Type": "image/jpeg", "Cache-Control": "private, max-age=3600" } });
}
