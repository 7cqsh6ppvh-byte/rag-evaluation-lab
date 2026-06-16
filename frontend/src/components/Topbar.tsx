"use client";

import Link from "next/link";
import { FlaskConical } from "lucide-react";
import DemoModeBadge from "./DemoModeBadge";

// Mobile-friendly top bar: shows the brand on small screens (sidebar is hidden there)
// and the demo/live indicator on every viewport.
export default function Topbar() {
  return (
    <header className="sticky top-0 z-10 flex items-center justify-between border-b border-gray-200 bg-white/90 px-4 py-3 backdrop-blur md:px-8">
      <Link href="/" className="flex items-center gap-2 md:hidden">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-white">
          <FlaskConical className="h-4 w-4" />
        </span>
        <span className="text-sm font-bold text-gray-900">RAG Eval Lab</span>
      </Link>
      <div className="hidden text-sm font-medium text-gray-500 md:block">
        RAG Evaluation Lab
      </div>
      <DemoModeBadge />
    </header>
  );
}
