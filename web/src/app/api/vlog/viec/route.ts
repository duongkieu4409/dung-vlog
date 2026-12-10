import { NextResponse } from "next/server";
import { randomBytes } from "crypto";
import { docJson, MA_VIEC, moKho } from "@/lib/vlog/kho";
import { goiTho } from "@/lib/vlog/tho";
import type { TrangThai, Viec } from "@/lib/vlog/kieu";

export const dynamic = "force-dynamic";
export async function GET() {
  try {
    const kho = moKho();
    const ds = await Promise.all((await kho.lietKe("viec")).filter((x) => MA_VIEC.test(x)).map(async (id) => {
      const [v, tt] = await Promise.all([docJson<Viec>(kho, `viec/${id}/viec.json`), docJson<TrangThai>(kho, `viec/${id}/trang_thai.json`)]);
      return v ? { id, tao_luc: v.tao_luc, so_video: v.video.length, pha: tt?.pha ?? "phan_tich" } : null;
    }));
    return NextResponse.json({ viec: ds.filter(Boolean).sort((a, b) => b!.tao_luc - a!.tao_luc) });
  } catch (e) { return NextResponse.json({ loi: (e as Error).message }, { status: 500 }); }
}

export async function POST(req: Request) {
  try {
    const b = await req.json();
    const video = (Array.isArray(b.video) ? b.video : []).slice(0, 40).map((v: { ma: unknown; ten: unknown }) => ({ ma: String(v.ma), ten: String(v.ten) }));
    if (!video.length) return NextResponse.json({ loi: "Chưa chọn video nào." }, { status: 400 });
    const id = randomBytes(8).toString("hex");
    const kho = moKho();
    const nhacCo = b.ai_nhin !== false ? (await kho.dsNguon(true).catch(() => [])).map((t) => t.ten) : [];     // để AI chọn nhạc theo tên
    const viec: Viec = { video, ai_nhin: b.ai_nhin !== false, tao_luc: Date.now() / 1000, nhac_co: nhacCo };
    await kho.ghi(`viec/${id}/viec.json`, JSON.stringify(viec));
    await goiTho(id, "phan-tich");
    return NextResponse.json({ id });
  } catch (e) { return NextResponse.json({ loi: (e as Error).message }, { status: 500 }); }
}
