import { NextResponse } from "next/server";
import { MA_VIEC } from "@/lib/vlog/kho";
import { goiTho } from "@/lib/vlog/tho";

export async function POST(_: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!MA_VIEC.test(id)) return NextResponse.json({ loi: "Mã việc không hợp lệ." }, { status: 400 });
  try { await goiTho(id, "dung"); return NextResponse.json({ ok: true }); }
  catch (e) { return NextResponse.json({ loi: (e as Error).message }, { status: 500 }); }
}
