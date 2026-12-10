import { NextResponse } from "next/server";
import { MA_VIEC, moKho } from "@/lib/vlog/kho";

export async function PUT(req: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!MA_VIEC.test(id)) return NextResponse.json({ loi: "Mã việc không hợp lệ." }, { status: 400 });
  const b = await req.text();
  if (b.length > 2_000_000) return NextResponse.json({ loi: "Dữ liệu quá lớn." }, { status: 413 });
  try { JSON.parse(b); } catch { return NextResponse.json({ loi: "Dữ liệu hỏng." }, { status: 400 }); }
  await moKho().ghi(`viec/${id}/duyet.json`, b);
  return NextResponse.json({ ok: true });
}
