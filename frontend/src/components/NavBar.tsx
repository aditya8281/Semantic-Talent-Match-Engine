"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const links = [
  { href: "/", label: "Search" },
  { href: "/review", label: "Analyze" },
  { href: "/health", label: "Health" },
  { href: "/settings", label: "Settings" },
];

export default function NavBar() {
  const pathname = usePathname();

  return (
    <header className="border-b border-ink-600 bg-ink-800">
      <div className="max-w-4xl mx-auto px-4 h-14 flex items-center gap-6">
        <span className="text-sm font-bold text-silk-400 tracking-tight">
          Talent Match
        </span>
        <nav className="flex gap-1" aria-label="Main navigation">
          {links.map((link) => {
            const isActive = pathname === link.href;
            return (
              <Link
                key={link.href}
                href={link.href}
                aria-current={isActive ? "page" : undefined}
                className={`px-3 py-1.5 text-sm font-medium rounded-md transition-colors ${
                  isActive
                    ? "bg-silk-500/20 text-silk-300"
                    : "text-ink-200 hover:text-ink-50 hover:bg-ink-600"
                }`}
              >
                {link.label}
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
