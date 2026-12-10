// Tạo dòng VLOG_MAT_KHAU_BAM từ mật khẩu bạn gõ. Mật khẩu không được lưu ở đâu, chỉ in ra chuỗi đã băm.
import { scryptSync, randomBytes } from "crypto";
import { createInterface } from "readline";
const rl = createInterface({ input: process.stdin, output: process.stderr });
rl.question("Mật khẩu muốn đặt (ít nhất 12 ký tự): ", (mk) => {
  rl.close();
  if (mk.length < 12) { console.error("Mật khẩu quá ngắn."); process.exit(1); }
  const muoi = randomBytes(16);
  console.log(`VLOG_MAT_KHAU_BAM=${muoi.toString("hex")}:${scryptSync(mk, muoi, 64).toString("hex")}`);
  console.log(`VLOG_BI_MAT=${randomBytes(32).toString("hex")}`);
});
