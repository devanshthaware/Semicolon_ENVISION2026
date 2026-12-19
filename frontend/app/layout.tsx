import type { Metadata } from "next";
import "./globals.css";
import "leaflet/dist/leaflet.css";
import { AppShell } from "@/components/layout/AppShell";

export const metadata: Metadata = {
  title: "AeroGuard AI | Airport Wildlife Intelligence",
  description:
    "PS08 Airport Wildlife Intelligence: historical FAA wildlife-strike analytics, airport explorer, seasonal forecasting, hotspot clustering, and explainable ML.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="font-sans bg-[#070d18] text-slate-100 antialiased">
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
