import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import { ThemeProvider } from "@/components/theme-provider";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: {
    default: "PlanVerdict — Review the Terraform change, not just the code",
    template: "%s · PlanVerdict",
  },
  description:
    "Paste a terraform show -json plan and get an explainable pre-merge review: destructive changes, IAM & security findings, blast radius, and AWS monthly cost delta.",
  other: {
    "darkreader-lock": "true",
  },
  openGraph: {
    title: "PlanVerdict — Terraform Plan Change-Review Engine",
    description:
      "Stateless pre-merge review for Terraform JSON plans: destructive changes, security & IAM findings, blast radius, and monthly AWS cost delta.",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" data-theme="dark" suppressHydrationWarning>
      <body
        className={`${geistSans.variable} ${geistMono.variable} min-h-screen bg-[var(--bg)] font-sans text-[var(--text)] antialiased flex flex-col`}
      >
        <ThemeProvider>
          <Navbar />
          <main className="flex-1">{children}</main>
          <Footer />
        </ThemeProvider>
      </body>
    </html>
  );
}
