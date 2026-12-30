import type { Metadata } from "next";
import { Suspense } from "react";
import { ReviewWorkspace } from "@/components/review-workspace";

export const metadata: Metadata = {
  title: "Workspace",
  description:
    "Interactive Terraform JSON plan reviewer with findings, blast radius graph, cost delta chart, and PR comment export.",
};

export default function ReviewPage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
          <div className="h-64 animate-pulse rounded-xl border border-[var(--border)] bg-[var(--surface)]" />
        </div>
      }
    >
      <ReviewWorkspace />
    </Suspense>
  );
}
