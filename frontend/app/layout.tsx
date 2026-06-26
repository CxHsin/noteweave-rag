import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Personal KB RAG",
  description: "A local-first personal knowledge base RAG prototype.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
