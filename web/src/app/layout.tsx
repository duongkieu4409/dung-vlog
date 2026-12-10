import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = { title: "Dựng vlog", description: "Chọn video trong Drive, web tự cắt ghép thành vlog." };
export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#0b0d12" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (<html lang="vi"><body>{children}</body></html>);
}
