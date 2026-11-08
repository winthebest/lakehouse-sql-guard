"""Compare what the checker says now with the recorded v3 verdicts, and with an earlier dev run.

    uv run python -m bench.leakage.compare_baseline --out results/leakage/<name>.json
        [--earlier results/leakage/<earlier compare>.json] [--seed 42]
        [--warehouse .warehouse/bench] [--round1 RUN_DIR --round2 RUN_DIR]

Per split of `splits.yaml` (and the Online Retail II cases) it lists, for the static and the
combined check: leaky cases that are not leaky any more (`leaky_lost`), clean cases that are leaky
now (`clean_newly_flagged`), leaky v3 cases that are clean now (`clean_fixed`), the number of cases
whose verdict changed, and the cases whose rule ids changed. With `--earlier`, the same lists are
made against the verdicts that earlier compare file implies (the baseline with its `rule_changes`
applied), so a case that an earlier dev round had fixed and that is flagged again shows up.

`--round1` and `--round2` name the folders `bench.realworld.run` wrote with the committed v3 specs
of each dbt round: the training models that were leaky in the baseline and are not now are listed.

The numbers are development numbers; nothing here is held-out evidence.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from bench.leakage import snapshot

BASELINE = snapshot.DEFAULT_OUT
MODES = ("static", "combined")


def _is_clean_case(case_id: str) -> bool:
    return "_clean_" in case_id


def compare_split(
    was: dict[str, dict[str, list[Any]]], now: dict[str, dict[str, list[Any]]]
) -> dict[str, Any]:
    """The lists described in the module text for one split; `was` and `now` map case id to
    `{mode: [verdict, score, rule ids]}`."""
    lost: dict[str, list[str]] = {m: [] for m in MODES}
    flagged: dict[str, list[str]] = {m: [] for m in MODES}
    fixed: dict[str, list[str]] = {m: [] for m in MODES}
    changed, rules = 0, []
    for case_id in sorted(was):
        before, after = was[case_id], now[case_id]
        if any(before[m][0] != after[m][0] for m in MODES):
            changed += 1
        if any(before[m][2] != after[m][2] for m in MODES):
            rules.append(case_id)
        for mode in MODES:
            was_leaky, is_leaky = before[mode][0] == "leaky", after[mode][0] == "leaky"
            if _is_clean_case(case_id):
                if was_leaky and not is_leaky:
                    fixed[mode].append(case_id)
                if not was_leaky and is_leaky:
                    flagged[mode].append(case_id)
            elif was_leaky and not is_leaky:
                lost[mode].append(case_id)
    return {
        "cases": len(was),
        "leaky_lost": lost,
        "clean_newly_flagged": flagged,
        "clean_fixed": fixed,
        "verdict_changed": changed,
        "rule_ids_changed": rules,
    }


def implied_by(baseline: dict[str, Any], earlier: dict[str, Any]) -> dict[str, Any]:
    """The verdicts an earlier compare file implies: the baseline, with the cases it lists under
    `rule_changes` replaced by what they were then."""
    implied = json.loads(json.dumps(baseline["leakage"]))
    for split, cases in earlier.get("rule_changes", {}).items():
        for case_id, change in cases.items():
            implied[split][case_id] = change["now"]
    return implied


def realworld_lost(was: dict[str, Any], now: dict[str, Any]) -> list[str]:
    """Training models that were leaky and are not any more, as `round/repo/model`."""
    lost = []
    for rnd, projects in was.items():
        for repo, project in projects.items():
            for name, model in project.get("models", {}).items():
                after = now.get(rnd, {}).get(repo, {}).get("models", {}).get(name, {})
                if model["verdict"] == "leaky" and after.get("verdict") != "leaky":
                    lost.append(f"{rnd}/{repo}/{name}")
    return lost


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--earlier", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--warehouse", type=Path, default=snapshot.ROOT / ".warehouse" / "bench")
    parser.add_argument("--round1", type=Path)
    parser.add_argument("--round2", type=Path)
    args = parser.parse_args(argv)

    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    now = snapshot.leakage_verdicts(args.seed, args.warehouse)
    report = {split: compare_split(baseline["leakage"][split], now[split]) for split in now}
    changes = {
        split: {
            case_id: {"was": baseline["leakage"][split][case_id], "now": reading}
            for case_id, reading in cases.items()
            if reading != baseline["leakage"][split][case_id]
        }
        for split, cases in now.items()
    }
    result: dict[str, Any] = {
        "dev": True,
        "baseline": str(BASELINE.relative_to(snapshot.ROOT)),
        "report": report,
        "rule_changes": {split: changed for split, changed in changes.items() if changed},
    }
    if args.earlier:
        earlier = json.loads(args.earlier.read_text(encoding="utf-8"))
        before = implied_by(baseline, earlier)
        result["against_earlier"] = {
            "file": args.earlier.name,
            "report": {split: compare_split(before[split], now[split]) for split in now},
        }
    if args.round1 and args.round2:
        real = {
            "round1": snapshot.realworld_verdicts(args.round1),
            "round2": snapshot.realworld_verdicts(args.round2),
        }
        result["realworld_leaky_lost"] = realworld_lost(baseline["realworld"], real)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    lost = {s: r["leaky_lost"] for s, r in report.items() if any(r["leaky_lost"].values())}
    print(f"leaky lost against the baseline: {lost or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
