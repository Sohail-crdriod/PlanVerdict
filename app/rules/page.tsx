import fs from "node:fs";
import path from "node:path";
import type { Metadata } from "next";
import type { RuleMetadata } from "@/lib/types";
import { RulesCatalog } from "@/components/rules-catalog";

export const metadata: Metadata = {
  title: "Rule Catalog",
  description: "Searchable catalog of all PlanVerdict security, IAM, destructive, cost, and operations rules.",
};

export default function RulesPage() {
  const filePath = path.join(process.cwd(), "public", "data", "rules.json");
  const data = JSON.parse(fs.readFileSync(filePath, "utf-8")) as {
    count: number;
    rules: RuleMetadata[];
  };
  return <RulesCatalog rules={data.rules} />;
}
