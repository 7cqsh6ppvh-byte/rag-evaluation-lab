"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import clsx from "clsx";
import {
  FlaskConical,
  GitCompareArrows,
  LayoutDashboard,
  ListChecks,
  PlayCircle,
  ShieldCheck,
  AlertTriangle,
} from "lucide-react";

const NAV = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/runs", label: "Eval Runs", icon: ListChecks },
  { href: "/compare", label: "Compare", icon: GitCompareArrows },
  { href: "/gate", label: "CI Gate", icon: ShieldCheck },
  { href: "/failures", label: "Failure Taxonomy", icon: AlertTriangle },
  { href: "/playground", label: "Playground", icon: PlayCircle },
];

export default function Sidebar() {
  const pathname = usePathname();

  const isActive = (href: string) =>
    href === "/" ? pathname === "/" : pathname.startsWith(href);

  return (
    <aside className="hidden w-60 shrink-0 border-r border-gray-200 bg-white md:flex md:flex-col">
      <div className="flex items-center gap-2 border-b border-gray-200 px-5 py-4">
        <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-white">
          <FlaskConical className="h-5 w-5" />
        </span>
        <div className="leading-tight">
          <div className="text-sm font-bold text-gray-900">RAG Eval Lab</div>
          <div className="text-[11px] text-gray-500">Quality dashboard</div>
        </div>
      </div>
      <nav className="flex-1 space-y-1 p-3">
        {NAV.map(({ href, label, icon: Icon }) => {
          const active = isActive(href);
          return (
            <Link
              key={href}
              href={href}
              aria-current={active ? "page" : undefined}
              className={clsx(
                "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                active
                  ? "bg-brand-50 text-brand-700"
                  : "text-gray-600 hover:bg-gray-50 hover:text-gray-900",
              )}
            >
              <Icon className="h-4 w-4 shrink-0" />
              {label}
            </Link>
          );
        })}
      </nav>
      <div className="border-t border-gray-200 p-4 text-[11px] leading-relaxed text-gray-400">
        Measures hit rate, groundedness &amp; citation coverage across retrieval
        strategies.
      </div>
    </aside>
  );
}
