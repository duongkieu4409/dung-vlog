import "server-only";
import { spawn } from "child_process";
import path from "path";
import { moKho } from "./kho";

/** Giao việc cho thợ xử lý. Có VLOG_GITHUB_TOKEN thì gọi GitHub Actions (chỉ gửi mã việc ngẫu nhiên); không thì chạy tho.py ngay trên máy này. */
export async function goiTho(viec: string, pha: "phan-tich" | "dung") {
  const kho = moKho();
  await kho.ghi(`viec/${viec}/trang_thai.json`, JSON.stringify({ pha: pha === "phan-tich" ? "phan_tich" : "dung", luc: Date.now() / 1000 }));
  for (const t of await kho.lietKe(`viec/${viec}/tien`))            // xoá tiến độ của lần chạy trước cùng pha
    if (pha === "dung" ? t.startsWith("dung_") : t.startsWith("v")) await kho.ghi(`viec/${viec}/tien/${t}`, JSON.stringify({ buoc: "chờ máy", luc: Date.now() / 1000 }));
  const token = process.env.VLOG_GITHUB_TOKEN;
  if (token) {
    const repo = process.env.VLOG_GITHUB_REPO ?? "duongkieu4409/dung-vlog";
    const r = await fetch(`https://api.github.com/repos/${repo}/actions/workflows/vlog.yml/dispatches`, {
      method: "POST", headers: { Authorization: `Bearer ${token}`, Accept: "application/vnd.github+json" },
      body: JSON.stringify({ ref: process.env.VLOG_GITHUB_NHANH ?? "main", inputs: { viec, pha } }) });
    if (!r.ok) throw new Error(`Không gọi được máy xử lý (GitHub trả về ${r.status}).`);
    return;
  }
  if (process.env.VERCEL) throw new Error("Web chưa có VLOG_GITHUB_TOKEN nên chưa gọi được máy xử lý.");
  const tho = process.env.VLOG_THO ?? path.join(process.cwd(), "..", "tho.py");
  spawn("python3", [tho, "chay", viec, pha], { detached: true, stdio: "ignore", env: process.env }).unref();
}
