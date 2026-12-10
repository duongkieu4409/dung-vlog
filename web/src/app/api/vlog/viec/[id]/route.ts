import { NextResponse } from "next/server";
import { docJson, MA_VIEC, moKho } from "@/lib/vlog/kho";
import type { Bang, Duyet, Tien, TrangThai, Viec } from "@/lib/vlog/kieu";

export const dynamic = "force-dynamic";
type P = { params: Promise<{ id: string }> };

export async function GET(req: Request, { params }: P) {
  const { id } = await params;
  if (!MA_VIEC.test(id)) return NextResponse.json({ loi: "Mã việc không hợp lệ." }, { status: 400 });
  try {
    const kho = moKho(), g = `viec/${id}`;
    const [viec, tt, tenTien] = await Promise.all([docJson<Viec>(kho, `${g}/viec.json`), docJson<TrangThai>(kho, `${g}/trang_thai.json`), kho.lietKe(`${g}/tien`)]);
    if (!viec) return NextResponse.json({ loi: "Không tìm thấy việc này (có thể đã tự xoá sau 72 giờ)." }, { status: 404 });
    const tien: Tien = {};
    await Promise.all(tenTien.map(async (t) => { const x = await docJson<Tien[string]>(kho, `${g}/tien/${t}`); if (x) tien[t.replace(".json", "")] = x; }));
    const canBang = new URL(req.url).searchParams.get("bang") === "1";
    const [bang, duyet] = canBang ? await Promise.all([docJson<Bang>(kho, `${g}/bang.json`), docJson<Duyet>(kho, `${g}/duyet.json`)]) : [undefined, undefined];
    return NextResponse.json({ viec: { so_video: viec.video.length, ten: viec.video.map((v) => v.ten), ai_nhin: viec.ai_nhin, tao_luc: viec.tao_luc },
      trang_thai: tt ?? { pha: "phan_tich", luc: viec.tao_luc }, tien, bang, duyet });
  } catch (e) { return NextResponse.json({ loi: (e as Error).message }, { status: 500 }); }
}

export async function DELETE(_: Request, { params }: P) {
  const { id } = await params;
  if (!MA_VIEC.test(id)) return NextResponse.json({ loi: "Mã việc không hợp lệ." }, { status: 400 });
  await moKho().xoa(`viec/${id}`);
  return NextResponse.json({ ok: true });
}
