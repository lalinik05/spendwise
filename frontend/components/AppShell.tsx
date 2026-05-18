"use client";

import { usePathname } from "next/navigation";
import Navbar from "./Navbar";
import Footer from "./Footer";
import MobileBottomNav from "./MobileBottomNav";

const AUTH_ROUTES = ["/login", "/register"];

export default function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const hideChrome = AUTH_ROUTES.includes(pathname);

  return (
    <div className="min-h-screen flex flex-col">
      {!hideChrome && <Navbar />}
      <main className="flex-1 pb-20 lg:pb-0">{children}</main>
      {!hideChrome && <Footer />}
      {!hideChrome && <MobileBottomNav />}
    </div>
  );
}
