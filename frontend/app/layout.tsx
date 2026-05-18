import type { Metadata } from "next";
import "./globals.css";
import Providers from "../components/Providers";
import AppShell from "../components/AppShell";

export const metadata: Metadata = {
  title: "SpendWise — Smart Finance",
  description: "AI-powered personal finance and expense management",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <Providers>
          <AppShell>{children}</AppShell>
        </Providers>
      </body>
    </html>
  );
}
