import type { Metadata } from "next";
import { Instrument_Serif, Inter, JetBrains_Mono } from "next/font/google";
import Link from "next/link";

import { PRACTICE } from "@/lib/data";
import "./globals.css";

// next/font downloads the files at build time and serves them from the site; the variables feed @theme in globals.css.
const serif = Instrument_Serif({
  variable: "--font-instrument-serif",
  weight: "400",
  style: ["normal", "italic"],
  subsets: ["latin"],
});
const sans = Inter({ variable: "--font-inter", subsets: ["latin"] });
const mono = JetBrains_Mono({ variable: "--font-jetbrains-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Gatekeeper: where the human sits in a support agent",
  description:
    "I built an airline support agent and measured which of its actions a human should approve: 4 review setups, " +
    "20 benchmark tasks, 3 tries each.",
};

const NAV = [
  { href: "/results", label: "Results" },
  { href: "/replay", label: "Replay" },
  { href: "/report", label: "Report" },
] as const;

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${serif.variable} ${sans.variable} ${mono.variable} antialiased`}>
      <body className="flex min-h-screen flex-col font-sans">
        {PRACTICE && (
          <p className="eyebrow border-b border-line bg-sunk px-4 py-2 text-center text-ink">
            Practice data · practice tasks, not the final run
          </p>
        )}
        <header className="border-b border-line">
          <nav className="mx-auto flex max-w-[1200px] items-center justify-between gap-4 px-4 py-4 sm:px-6">
            <Link href="/" className="font-serif text-2xl leading-8">
              Gatekeeper
            </Link>
            <ul className="flex gap-5 text-sm print:hidden">
              {NAV.map((item) => (
                <li key={item.href}>
                  <Link href={item.href} className="text-ink-muted hover:text-ink">
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>
        </header>
        <main className="mx-auto w-full max-w-[1200px] flex-1 px-4 sm:px-6">{children}</main>
        <footer className="border-t border-line">
          <p className="mx-auto max-w-[1200px] px-4 py-6 text-sm text-ink-muted sm:px-6 print:py-2">
            Built by{" "}
            <a href="https://github.com/ShreyasReddy77" className="underline decoration-line underline-offset-4 hover:text-ink">
              Shreyas Reddy
            </a>{" "}
            · Fictional airline, real public benchmark (tau2-bench airline).
          </p>
        </footer>
      </body>
    </html>
  );
}
