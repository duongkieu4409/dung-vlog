import { NextResponse } from "next/server";
import { dungDrive, moKho } from "@/lib/vlog/kho";

export const dynamic = "force-dynamic";
export async function GET() {
  try {
    const kho = moKho();
    const [video, nhac, dungLuong] = await Promise.all([kho.dsNguon(), kho.dsNguon(true), kho.dungLuong()]);
    return NextResponse.json({ video, nhac, dung_luong: dungLuong, drive: dungDrive() });
  } catch (e) { return NextResponse.json({ loi: (e as Error).message }, { status: 500 }); }
}
