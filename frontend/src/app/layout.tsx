import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "MRKT Analyzer — Telegram Gifts Terminal",
  description: "Bloomberg-style analytical radar for undervalued Telegram NFT gifts.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen">{children}</body>
    </html>
  );
}
