"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Menu, X, LogOut } from "lucide-react";
import { useState } from "react";
import { useAuth } from "../hooks/useAuth";
import ThemeToggle from "./ThemeToggle";

const navLinks = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/transactions", label: "Transactions" },
  { href: "/analytics", label: "Analytics" },
  { href: "/groups", label: "Groups" },
  { href: "/budgets", label: "Budgets" },
  { href: "/savings-goals", label: "Goals" },
  { href: "/reminders", label: "Reminders" },
  { href: "/profile", label: "Profile" },
];

export default function Navbar() {
  const { user, logout, isAuthenticated } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(false);

  const handleLogout = () => {
    logout();
    router.push("/login");
  };

  return (
    <nav className="sticky top-0 z-50 border-b border-zinc-200/80 dark:border-zinc-800/80 bg-white/70 dark:bg-zinc-950/70 backdrop-blur-xl">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
        <Link
          href={isAuthenticated ? "/dashboard" : "/"}
          className="text-xl font-bold bg-gradient-to-r from-indigo-500 to-violet-500 bg-clip-text text-transparent"
        >
          SpendWise
        </Link>

        <div className="hidden xl:flex items-center gap-1">
          {isAuthenticated &&
            navLinks.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                className={`px-3 py-2 rounded-lg text-sm font-medium transition ${
                  pathname === link.href
                    ? "bg-indigo-500/15 text-indigo-600 dark:text-indigo-400"
                    : "text-zinc-600 dark:text-zinc-400 hover:text-indigo-500"
                }`}
              >
                {link.label}
              </Link>
            ))}
        </div>

        <div className="hidden xl:flex items-center gap-3">
          <ThemeToggle />
          {isAuthenticated ? (
            <>
              <span className="text-sm text-zinc-500 dark:text-zinc-400 max-w-[120px] truncate">
                {user?.name}
              </span>
              <button
                type="button"
                onClick={handleLogout}
                className="flex items-center gap-2 px-3 py-2 rounded-xl bg-rose-500/10 text-rose-600 dark:text-rose-400 hover:bg-rose-500/20 text-sm"
              >
                <LogOut size={16} />
                Logout
              </button>
            </>
          ) : (
            <>
              <Link href="/login" className="px-4 py-2 text-sm rounded-xl hover:bg-zinc-100 dark:hover:bg-zinc-800">
                Login
              </Link>
              <Link href="/register" className="px-4 py-2 text-sm rounded-xl bg-indigo-600 text-white hover:bg-indigo-500">
                Register
              </Link>
            </>
          )}
        </div>

        <button type="button" className="xl:hidden p-2" onClick={() => setOpen(!open)} aria-label="Menu">
          {open ? <X size={22} /> : <Menu size={22} />}
        </button>
      </div>

      {open && (
        <div className="xl:hidden border-t border-zinc-200 dark:border-zinc-800 px-4 py-4 space-y-1 bg-white dark:bg-zinc-950">
          {isAuthenticated &&
            navLinks.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                onClick={() => setOpen(false)}
                className={`block px-3 py-2 rounded-lg text-sm ${
                  pathname === link.href ? "bg-indigo-500/15 text-indigo-500" : ""
                }`}
              >
                {link.label}
              </Link>
            ))}
          <div className="pt-3 flex items-center justify-between">
            <ThemeToggle />
            {isAuthenticated && (
              <button type="button" onClick={handleLogout} className="text-sm text-rose-500">
                Logout
              </button>
            )}
          </div>
        </div>
      )}
    </nav>
  );
}
