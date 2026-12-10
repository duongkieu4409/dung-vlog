// Khung riêng của phần dựng vlog. Khi ghép vào web Edit Video, thay bằng khung chung của web đó.
export default function KhungVlog({ children }: { children: React.ReactNode }) {
  return <div className="mx-auto min-h-dvh w-full max-w-[640px] px-4 pb-32 pt-5">{children}</div>;
}
