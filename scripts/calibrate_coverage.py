#!/usr/bin/env python
"""Measure where the coverage threshold should sit, per language.

The coverage threshold compares the top retrieved clause's similarity score
against a fixed cut-off: below it, the agent concludes the standards do not
cover the question and refers it to a reviewer instead of judging it. The
scores come from the embedding model, so the cut-off belongs to the model:
text-embedding-3-large scored everything lower than Qwen3 does, and Qwen3
scores English higher than Arabic.

This runs the production retrieval path (fusion and reranking, as configured)
over the golden set's real questions and its out-of-scope questions, and prints
both score distributions and how each candidate threshold would split them.
It makes no LLM calls. Choosing the number stays a judgement: a real question
below the line is over-referred, an off-topic one above it reaches the model.

Usage:
    python scripts/calibrate_coverage.py                 # both languages
    python scripts/calibrate_coverage.py --lang ar
    python scripts/calibrate_coverage.py --collection aaoifi_ss_candidate
"""

from __future__ import annotations

import argparse
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.agent.nodes import AgentDeps, plan_retrieval, retrieve  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.rag.ingest import build_embedder, build_store  # noqa: E402
from eval_retrieval import SETS, _build_reranker  # noqa: E402


def top_score(deps: AgentDeps, query: str, lang: str) -> float:
    state = {
        "query": query, "lang": lang, "retrieval_round": 0, "node_path": [],
        "errors": [], "features": [], "concepts": [],
    }
    plan_retrieval(state, deps)
    retrieve(state, deps)
    return state.get("top_score", 0.0)


def separation(inside: list[float], outside: list[float]) -> float:
    """Probability a real question outscores an off-topic one (ROC AUC)."""
    pairs = [(i > o) + 0.5 * (i == o) for i in inside for o in outside]
    return sum(pairs) / len(pairs) if pairs else 0.0


def report(lang: str, inside: list[float], outside: list[float], current: float) -> None:
    inside, outside = sorted(inside), sorted(outside, reverse=True)
    print(f"\n[{lang}]  {len(inside)} real questions, {len(outside)} out of scope")
    print(f"  real         min {inside[0]:.3f}  median {statistics.median(inside):.3f}")
    print(f"  out of scope max {outside[0]:.3f}  median {statistics.median(outside):.3f}")
    print(f"  separation (AUC) {separation(inside, outside):.3f}")
    print(f"  lowest real      {[round(x, 3) for x in inside[:6]]}")
    print(f"  highest off      {[round(x, 3) for x in outside[:6]]}")
    print("\n  threshold  real below  off-topic through")
    candidates = sorted({round(x, 2) for x in inside[:6] + outside[:6]} | {current})
    for t in candidates:
        below = sum(x < t for x in inside)
        through = sum(x >= t for x in outside)
        mark = "  <- current" if t == current else ""
        print(f"  {t:>9.2f}  {below:>10}  {through:>17}{mark}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lang", choices=sorted(SETS), action="append")
    parser.add_argument("--collection", help="override QDRANT_COLLECTION")
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    settings = get_settings()
    if args.collection:
        settings = settings.model_copy(update={"qdrant_collection": args.collection})
    if settings.missing_required():
        print(f"ERROR: missing {settings.missing_required()}", file=sys.stderr)
        return 2

    deps = AgentDeps(
        llm=None,
        embedder=build_embedder(settings),
        store=build_store(settings),
        top_k=settings.retrieval_top_k,
        reranker=_build_reranker(settings) if settings.rerank_enabled else None,
    )
    print(f"collection : {settings.qdrant_collection}")
    print(f"embedding  : {settings.openrouter_embedding_model}")
    print(f"rerank     : {settings.rerank_model if settings.rerank_enabled else 'OFF'}")

    thresholds = settings.score_thresholds()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for lang in args.lang or sorted(SETS, reverse=True):
            cases, out_of_scope = SETS[lang]
            inside = list(pool.map(lambda c: top_score(deps, c.query, lang), cases))
            outside = list(pool.map(lambda q: top_score(deps, q, lang), out_of_scope))
            report(lang, inside, outside, thresholds[lang])
    return 0


if __name__ == "__main__":
    sys.exit(main())
