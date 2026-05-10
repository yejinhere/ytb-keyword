import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "YouTube 구매전환 키워드 헌터",
  description: "중년 건강기능식품·다이어트식품 키워드 발굴·검증",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ko">
      <body className="bg-white text-zinc-900">{children}</body>
    </html>
  );
}
