"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const links = [
  { href: "/", label: "Dashboard" },
  { href: "/events", label: "Evenimente" },
  { href: "/provider-coverage", label: "Acoperire provider" },
  { href: "/opportunities", label: "Oportunități" },
];

export function HeaderNav() {
  const pathname = usePathname();

  return (
    <nav aria-label="Navigație principală" className="nav-scroll">
      {links.map((link) => {
        const active = link.href === "/" ? pathname === "/" : pathname.startsWith(link.href);
        return (
          <Link
            aria-current={active ? "page" : undefined}
            className={`nav-link ${active ? "nav-link-active" : ""}`}
            href={link.href}
            key={link.href}
          >
            {link.label}
          </Link>
        );
      })}
    </nav>
  );
}
