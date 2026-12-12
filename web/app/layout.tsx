import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "fullstack-ai-chat",
  description: "Streaming chat, built like a product.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
