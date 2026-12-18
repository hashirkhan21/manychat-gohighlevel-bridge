"""Send contacts already in ManyChat to GoHighLevel.

    python scripts/backfill.py export.csv                  # dry run: shows what would be sent
    python scripts/backfill.py export.csv --apply          # sends, using GHL_* settings from the environment
    python scripts/backfill.py export.csv --report out.csv # also saves a row-by-row report

Export the contacts from ManyChat (Contacts > select > Export to CSV) first.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.backfill import read_export, run_backfill, summarise, write_report  # noqa: E402
from app.config import Settings  # noqa: E402
from app.ghl import GHLClient  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export", type=Path, help="ManyChat contacts export (CSV)")
    ap.add_argument("--apply", action="store_true", help="actually send to GoHighLevel (default: dry run)")
    ap.add_argument("--report", type=Path, help="write a row-by-row CSV report here")
    args = ap.parse_args(argv)

    settings = Settings.from_env()
    crm = None
    if args.apply:
        missing = [k for k, v in {"GHL_TOKEN": settings.ghl_token, "GHL_LOCATION_ID": settings.ghl_location_id,
                                  "GHL_PIPELINE_ID": settings.ghl_pipeline_id,
                                  "GHL_STAGE_NEW_LEAD_ID": settings.ghl_stage_new_lead_id}.items() if not v]
        if missing:
            print("Missing settings for --apply: " + ", ".join(missing), file=sys.stderr)
            return 2
        crm = GHLClient(settings.ghl_token, settings.ghl_location_id)

    rows = read_export(args.export)
    outcomes = run_backfill(rows, settings, crm, apply=args.apply)
    for o in outcomes:
        print(f"row {o.row:>4}  {o.status:<18} {o.email}  {o.detail}")
    print("\nSummary:", ", ".join(f"{k}: {v}" for k, v in summarise(outcomes).items()))
    if not args.apply:
        print("Dry run: nothing was sent. Re-run with --apply to send.")
    if args.report:
        write_report(outcomes, args.report)
        print(f"Report written to {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
