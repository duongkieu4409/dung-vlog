#!/bin/zsh
# Đặt khoá GitHub (để web gọi máy xử lý vlog) cho cả web chính Klipo và web dung-vlog. Chữ dán vào không hiện ra, không lưu vào file.
set -e
GOC="$(cd "$(dirname "$0")/.." && pwd)"
read -s "TOKEN?Dán khoá github_pat_... vào đây (không hiện chữ) rồi Enter: "; echo
[ -n "$TOKEN" ] || { echo "Chưa dán khoá. Chạy lại lệnh."; exit 1 }
cd "$GOC" && printf %s "$TOKEN" | npx vercel env add VLOG_GITHUB_TOKEN production --force >/dev/null 2>&1 && echo "  Web chính: đã đặt VLOG_GITHUB_TOKEN"
cd "$GOC/dung-vlog/web" && printf %s "$TOKEN" | npx vercel env add VLOG_GITHUB_TOKEN production --force >/dev/null 2>&1 && echo "  Web dung-vlog: đã đặt VLOG_GITHUB_TOKEN"
echo "Xong. Báo lại để đưa web lên lại."
