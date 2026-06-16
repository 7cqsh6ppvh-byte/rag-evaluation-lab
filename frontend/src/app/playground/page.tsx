"use client";

import PageHeader from "@/components/PageHeader";
import Playground from "@/components/Playground";

export default function PlaygroundPage() {
  return (
    <div>
      <PageHeader
        title="Ingest & Query Playground"
        subtitle="Index ad-hoc documents and run grounded queries against the retrieval engine."
      />
      <Playground />
    </div>
  );
}
