#!/bin/zsh
# Chạy MỘT lần sau khi web đã lên Vercel: đặt tài khoản + mật khẩu và khoá để web gọi máy GitHub.
# Mọi thứ bạn gõ đi thẳng tới Vercel và GitHub, không in ra màn hình, không lưu vào file nào trong repo.
set -e
cd "$(dirname "$0")/web"
REPO=duongkieu4409/dung-vlog
WEB=https://dung-vlog.vercel.app

dat() {   # dat TÊN GIÁ_TRỊ : ghi (đè) một biến production trên Vercel
  npx vercel env rm "$1" production --yes >/dev/null 2>&1 || true
  printf %s "$2" | npx vercel env add "$1" production >/dev/null 2>&1 && echo "  Vercel: đã đặt $1"
}

echo "1/2  Tài khoản và mật khẩu để vào web"
read "TK?Tên đăng nhập muốn đặt: "
read -s "MK?Mật khẩu (ít nhất 12 ký tự, gõ không hiện chữ): "; echo
read -s "MK2?Gõ lại mật khẩu: "; echo
[ "$MK" = "$MK2" ] || { echo "Hai lần gõ không giống nhau. Chạy lại lệnh."; exit 1 }
[ ${#MK} -ge 12 ] || { echo "Mật khẩu ngắn hơn 12 ký tự. Chạy lại lệnh."; exit 1 }
BAM=$(MK="$MK" node -e 'const c=require("crypto");const m=c.randomBytes(16);process.stdout.write(m.toString("hex")+":"+c.scryptSync(process.env.MK,m,64).toString("hex"))')
dat VLOG_TAI_KHOAN "$TK"
dat VLOG_MAT_KHAU_BAM "$BAM"
dat VLOG_BI_MAT "$(node -e 'process.stdout.write(require("crypto").randomBytes(32).toString("hex"))')"

echo
echo "2/2  Khoá để web gọi máy xử lý trên GitHub"
echo "Mở https://github.com/settings/personal-access-tokens/new rồi chọn:"
echo "  Repository access: Only select repositories -> dung-vlog"
echo "  Permissions -> Repository permissions -> Actions: Read and write"
echo "Bấm Generate token, chép chuỗi bắt đầu bằng github_pat_"
read -s "TOKEN?Dán khoá vào đây (không hiện chữ) rồi Enter: "; echo
[ -n "$TOKEN" ] || { echo "Chưa dán khoá. Chạy lại lệnh."; exit 1 }
dat VLOG_GITHUB_TOKEN "$TOKEN"

echo
echo "Đưa web lên lại để nhận cấu hình mới (khoảng 1 phút)..."
npx vercel deploy --prod --yes >/dev/null 2>&1 && echo "Xong. Mở $WEB/vlog và đăng nhập bằng tài khoản vừa đặt."
