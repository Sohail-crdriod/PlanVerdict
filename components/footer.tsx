import Link from "next/link";

export function Footer() {
  return (
    <footer className="border-t border-[var(--border)] bg-[var(--bg)]">
      <div className="mx-auto flex max-w-7xl flex-col gap-4 px-4 py-8 text-xs text-[var(--text-muted)] sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <div className="flex flex-col gap-1">
          <p className="font-medium text-[var(--text)]">
            PlanVerdict — Stateless Terraform plan review
          </p>
          <p>
            No accounts, no database, no request-body logging. Sensitive plan values are masked automatically.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-5">
          <Link href="/review" className="hover:text-[var(--text)]">
            Workspace
          </Link>
          <Link href="/rules" className="hover:text-[var(--text)]">
            Rules
          </Link>
          <Link href="/how-it-works" className="hover:text-[var(--text)]">
            How it works
          </Link>
          <a
            href="https://github.com/Sohail-crdriod/PlanVerdict"
            target="_blank"
            rel="noreferrer"
            className="hover:text-[var(--text)]"
          >
            GitHub
          </a>
          <span>MIT License</span>
        </div>
      </div>
    </footer>
  );
}
