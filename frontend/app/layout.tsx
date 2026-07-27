import type { Metadata, Viewport } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { Providers } from "./providers";

const inter = Inter({
  subsets: ["latin", "cyrillic"],
  variable: "--font-sans",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: {
    default: "YUKAI — AI yuk tashish platformasi",
    template: "%s · YUKAI",
  },
  description:
    "O'zbekiston yuk mashinalari kilometrlarining 40% ini bo'sh bosib o'tadi. YUKAI buni sun'iy intellekt bilan hal qiladi.",
  applicationName: "YUKAI",
  openGraph: {
    title: "YUKAI — AI yuk tashish platformasi",
    description:
      "Har bir yukni allaqachon o'sha yo'nalishda ketayotgan mashinaga moslashtiramiz. Bo'sh qaytish — to'langan reysga aylanadi.",
    type: "website",
    locale: "uz_UZ",
  },
};

export const viewport: Viewport = {
  themeColor: "#09090b",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="uz" className={`${inter.variable} ${jetbrainsMono.variable} dark`}>
      <body className="min-h-dvh bg-background font-sans text-foreground">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
