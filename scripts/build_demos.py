"""Run with the project Python environment to refresh the paired SSH plans and demo ZIP."""

import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
DEMOS = ROOT / "public/demos"
SAMPLES = ROOT / "public/samples"


def main() -> None:
    DEMOS.mkdir(exist_ok=True)
    plan = json.loads((SAMPLES / "open-bastion.json").read_text())
    group = next(c for c in plan["resource_changes"] if c["type"] == "aws_security_group")
    plan = {k: plan[k] for k in ("format_version", "terraform_version")}
    plan["resource_changes"] = [group]
    ingress = group["change"]["after"]["ingress"]
    ingress.pop()  # Isolate the SSH rule.
    with ZipFile(DEMOS / "PlanVerdict.zip", "w", ZIP_DEFLATED) as bundle:
        for name, network in [("01-public-ssh", "0.0.0.0/0"), ("02-private-ssh", "10.10.1.0/24")]:
            ingress[0]["cidr_blocks"] = [network]
            path = DEMOS / f"{name}.json"
            path.write_text(json.dumps(plan, indent=2) + "\n")
            bundle.write(path, path.name)
        for slug in ("prod-db-replacement", "open-bastion", "clean-change"):
            path = SAMPLES / f"{slug}.json"
            bundle.write(path, path.name)


if __name__ == "__main__":
    main()
