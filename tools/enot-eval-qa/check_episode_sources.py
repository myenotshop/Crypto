"""Read-only UI01 preflight, no imports from the candidate.

python -I -B check_episode_sources.py path/to/tools
python -I -B check_episode_sources.py extracted/tools --reference trusted/tools

The reference must be a separate, verified LF checkout of the intended revision.
This checks the Python modules only, not the launchers or an archive signature.
"""
import argparse
from pathlib import Path
import sys

# Dependency floor from scout-ui/package.py at 1c77623a. Check extras too.
REQUIRED = {
    "brain02": "fixture focus_session journal link_m1 review",
    "enot-eval": (
        "audit_schedule capital case_desktop case_export case_pairs case_screen costs "
        "efficiency entry_eligibility equity_grid exit_eligibility filter_evidence linked listing_radar "
        "m1_horizon m1_turnover memory minute_chart paired_order panel partial_results radar_rehearsal "
        "test_intent test_listing_radar test_m1_turnover test_trial test_verified_radar tick_horizon trial volume_scan"
    ),
}


def ordinary(path):
    if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
        raise ValueError(f"linked path: {path}")
    return path


def read(path):
    if not ordinary(path).is_file():
        raise ValueError(f"missing or non-regular module: {path}")
    data = path.read_bytes()
    if b"\r" in data:
        raise ValueError(f"CR in source, expected LF: {path}")
    return data


def verify(tools, reference=None):
    ordinary(tools)
    if reference is not None:
        if ordinary(reference).samefile(tools):
            raise ValueError("use an independent reference")
    count = 0
    for folder, modules in REQUIRED.items():
        root = ordinary(tools / folder)
        if reference is not None:
            expected = ordinary(reference / folder)
        names = {name + ".py" for name in modules.split()}
        names.update(p.name for p in root.iterdir() if p.suffix.lower() == ".py")
        for name in sorted(names):
            data = read(root / name)
            if reference is not None and data != read(expected / name):
                raise ValueError(f"source differs from reference: {folder}/{name}")
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tools", type=Path)
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    try:
        count = verify(args.tools, args.reference)
    except (ValueError, OSError) as error:
        print(f"STOP: {error}", file=sys.stderr)
        return 1
    print(f"{count} Python modules: LF" + (", byte match" if args.reference else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
