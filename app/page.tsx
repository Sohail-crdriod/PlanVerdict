import Link from "next/link";
import { FileUp, LockKeyhole, Play } from "lucide-react";
import { PlanArt } from "@/components/plan-art";
import { LandingPreview } from "@/components/landing-preview";

export default function HomePage() {
  return (
    <div>
      <section className="hero">
        <div className="mx-auto grid max-w-7xl items-center px-4 sm:px-6 lg:grid-cols-[1.1fr_1fr]">
          <div className="relative z-10 pt-12 lg:py-20">
            <div className="flex items-center gap-2.5 font-mono text-xs font-medium tracking-[.13em] text-accent">
              <span className="h-px w-7 bg-accent" /> TERRAFORM PLAN REVIEW
            </div>
            <h1 className="mt-6 text-[clamp(2.1rem,5vw,4.35rem)] leading-[1.055] font-semibold tracking-[-.058em]">
              Catch risky changes
              <br />
              <span>before you apply.</span>
            </h1>
            <p className="mt-6 max-w-[540px] text-base leading-relaxed text-text-muted sm:text-[19px]">
              See what your Terraform plan could break, which services depend on it, and how your AWS
              bill could change.
            </p>
            <div className="mt-8 flex flex-wrap gap-3 text-sm font-semibold sm:text-base">
              <Link href="/review?sample=prod-db-replacement" className="primary hero-link">
                <Play size={16} fill="currentColor" /> Try live demo
              </Link>
              <Link href="/review" className="hero-link border bg-surface hover:bg-surface-2">
                <FileUp size={18} /> Review a plan
              </Link>
            </div>
            <p className="mt-5 flex items-center gap-2 text-[13px] text-text-muted">
              <LockKeyhole size={14} /> No sign-up or AWS credentials required
            </p>
          </div>
          <PlanArt />
        </div>
      </section>
      <LandingPreview />
    </div>
  );
}
