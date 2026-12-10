#!/bin/zsh
# Lấy khoá Drive mới rồi đưa lên Vercel và GitHub. Chạy khi web báo Drive hết quyền, hoặc sau khi đổi chế độ ứng dụng Google.
# Giá trị khoá không in ra màn hình.
set -e
cd "$(dirname "$0")"
python3 lay-khoa-drive.py
cd web
n=GDRIVE_REFRESH_TOKEN
gia=$(grep "^$n=" .env.local | tail -1 | cut -d= -f2- | tr -d '\n"')
[ -n "$gia" ] || { echo "Chưa có khoá mới trong web/.env.local."; exit 1 }
npx vercel env rm $n production --yes >/dev/null 2>&1 || true
printf %s "$gia" | npx vercel env add $n production >/dev/null 2>&1 && echo "  Vercel: đã đặt $n"
printf %s "$gia" | gh secret set $n -R duongkieu4409/dung-vlog >/dev/null && echo "  GitHub: đã đặt $n"
echo "Đưa web lên lại (khoảng 1 phút)..."
npx vercel deploy --prod --yes >/dev/null 2>&1 && echo "Xong."
