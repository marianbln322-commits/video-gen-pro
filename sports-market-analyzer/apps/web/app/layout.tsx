import type { Metadata } from "next";
import type { ReactNode } from "react";
import { SiteHeader } from "@/components/site-header";
import { ResponsibleUseNotice, SyntheticBadge } from "@/components/ui";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Market Lens | Analiză cote sportive", template: "%s | Market Lens" },
  description: "Interfață analitică pentru monitorizarea transparentă a evenimentelor și cotelor sportive sintetice.",
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="ro">
      <body>
        <div className="ambient-grid" aria-hidden="true" />
        <SiteHeader />
        <main className="shell relative z-10 py-8 sm:py-10">{children}</main>
        <footer className="relative z-10 mt-10 border-t border-white/7">
          <div className="shell grid gap-5 py-7 lg:grid-cols-[1fr_auto] lg:items-center">
            <ResponsibleUseNotice compact />
            <div className="flex flex-col items-start gap-2 lg:items-end">
              <SyntheticBadge />
              <p className="text-xs text-slate-600">Fus orar: Europe/Bucharest · Cote zecimale</p>
            </div>
          </div>
        </footer>
      </body>
    </html>
  );
}
