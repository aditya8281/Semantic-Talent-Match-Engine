import type { Metadata } from "next";
import NavBar from "@/components/NavBar";
import "./globals.css";

export const metadata: Metadata = {
  title: "Semantic Talent Match Engine",
  description: "AI-powered resume-job description matching",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-ink-950 text-ink-50 antialiased">
        <NavBar />
        {children}
      </body>
    </html>
  );
}
