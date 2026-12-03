"""Check that the Arabic and English extractions agree clause by clause.

The two AAOIFI editions mostly share clause numbering, so a clause id such as
``SS-08/2/1/1`` usually exists in both. Disagreement between them is the main
way to find extraction faults: a missed clause opener, a wrapped
cross-reference read as a clause, or reversed digits.

The editions are not identical, though. Investigating every mismatch (Dec 2026,
at 93.9% overlap) found no remaining Arabic parsing fault. What is left is
genuine edition difference:
- Arabic numbers sub-items ``3/3/1..5`` where English letters them ``a) b)``,
  which leaves the English parent as one rule and the Arabic parent as a heading.
- Clauses merged in one edition and split in the other (SS-08 2/2/6-8).
- Whole sections renumbered: English SS-47 has an extra early section, so its
  3/1 is Arabic 2/1.
- Standards 55-58 exist only in the Arabic edition.

Retrieval never pairs clauses across languages, so these differences are
harmless. The threshold below is a regression guard set just under the measured
overlap, not a quality target.

Usage:
    python scripts/align_editions.py              # summary + worst standards
    python scripts/align_editions.py --standard 8 # list one standard's mismatches
"""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.rag.aaoifi import extract_clauses  # noqa: E402
from app.rag.aaoifi_ar import extract_clauses_ar  # noqa: E402
from app.rag.ingest import AAOIFI_PDF, AAOIFI_PDF_AR  # noqa: E402

TARGET_OVERLAP = 0.93


def _numbers_by_standard(clauses) -> dict[int, set[str]]:
    out: dict[int, set[str]] = defaultdict(set)
    for c in clauses:
        out[c.standard_no].add(c.number)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--standard", type=int, help="list mismatches for one standard")
    parser.add_argument("--en", type=Path, default=AAOIFI_PDF)
    parser.add_argument("--ar", type=Path, default=AAOIFI_PDF_AR)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    en = _numbers_by_standard(extract_clauses(args.en))
    ar = _numbers_by_standard(extract_clauses_ar(args.ar))

    shared = sorted(set(en) & set(ar))
    only_en = sorted(set(en) - set(ar))
    only_ar = sorted(set(ar) - set(en))

    if args.standard is not None:
        n = args.standard
        print(f"Standard {n}: en={len(en.get(n, ()))} ar={len(ar.get(n, ()))}")
        print("  missing in ar:", sorted(en.get(n, set()) - ar.get(n, set())))
        print("  extra in ar:  ", sorted(ar.get(n, set()) - en.get(n, set())))
        return 0

    rows = []
    matched = union = 0
    for n in shared:
        both = en[n] & ar[n]
        either = en[n] | ar[n]
        matched += len(both)
        union += len(either)
        rows.append((len(both) / len(either), n, len(en[n]), len(ar[n]), len(both)))

    overlap = matched / union if union else 0.0
    print(f"standards: en={len(en)} ar={len(ar)} shared={len(shared)}")
    print(f"only in en: {only_en}")
    print(f"only in ar: {only_ar}")
    print(f"clause overlap on shared standards: {matched}/{union} = {overlap:.1%}")
    print("\nworst standards (overlap, no, en, ar, matched):")
    for ratio, n, ne, na, nb in sorted(rows)[:12]:
        print(f"  {ratio:6.1%}  SS-{n:02d}  en={ne:4d} ar={na:4d} matched={nb:4d}")

    passed = overlap >= TARGET_OVERLAP
    print(f"\n{'PASS' if passed else 'FAIL'}: target {TARGET_OVERLAP:.0%}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
