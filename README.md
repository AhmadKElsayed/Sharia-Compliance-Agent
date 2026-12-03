# Motabeq (مطابق) — Sharia Compliance Agent

**Motabeq** (*مطابق*, Arabic for "conforming") is an AI agent that assesses whether a proposed financial product or transaction is
Sharia-compliant, returning a structured verdict — `COMPLIANT`, `NON_COMPLIANT`
or `NEEDS_REVIEW` — grounded in cited clauses from the AAOIFI *Shari'ah
Standards*.

Built for an internal compliance team: a reviewer asks a question in plain
English and gets back an auditable answer with the exact clauses that support
it, plus everything the agent could not determine.

**Live:** <https://sharia-compliance-agent.onrender.com/docs> · no sign-in
required

> **The knowledge base is the real thing.** Not a synthesised or summarised
> corpus — this indexes the actual published AAOIFI *Shari'ah Standards*, both
> editions, parsed clause by clause from the source PDFs: the **English** edition
> (1,264 pages, 54 standards, 1,978 normative clauses) and the authoritative
> **Arabic** edition (1,388 pages, 58 standards, 2,186 clauses). Ask in Arabic and
> the answer is in Arabic, cited from the Arabic text. Every citation resolves to a
> real AAOIFI rule number a reviewer can look up in the book.

> **Decision support, not a ruling.** Every response carries a disclaimer and
> requires review by a qualified Sharia reviewer. It does not substitute for
> Sharia Supervisory Board approval.

**Design document:** [`DESIGN.pdf`](DESIGN.pdf) — architecture decisions and what
was ruled out, scaling to 50,000 queries/day, the eval framework, observability,
CBUAE/PDPL risks, and what was cut. Rendered from [`DESIGN.md`](DESIGN.md) by
`scripts/build_documentation_pdf.py`, so the two cannot drift apart.

---

## What it does

```bash
curl -X POST https://sharia-compliance-agent.onrender.com/assess \
  -H "Content-Type: application/json" \
  -d '{"query": "Can we charge a late payment penalty on a Murabaha and keep it as bank income?"}'
```

> The free instance sleeps after 15 minutes idle, so the first request may take
> ~50s to cold-start. Subsequent assessments run in 9–25s.

```json
{
  "verdict": "NON_COMPLIANT",
  "confidence": 0.869,
  "rule": "grounded_prohibition",
  "rationale": "Prohibited under: Late payment penalty retained as bank income (riba).",
  "findings": [
    {
      "issue": "Late payment penalty retained as bank income (riba)",
      "severity": "PROHIBITED",
      "explanation": "The proposal explicitly charges a late payment penalty on a deferred Murabahah and keeps it as bank income. SS-08/4/8 states that after the Murabahah sale, it is not permitted to demand any extra payment for delay in payment...",
      "citations": [
        {
          "chunk_id": "SS-08/4/8",
          "doc_id": "SS-08",
          "section": "4/8",
          "title": "Murabahah",
          "quote": "It is not permitted subsequently to demand any extra payment either in consideration of extra time given for payment or for delay in payment that may be for a reason or no reason."
        }
      ]
    }
  ],
  "open_questions": [
    "Whether the bank is willing to restructure the penalty so that any amount collected is not retained as income...",
    "The exact mechanism for calculating the penalty and whether it is tied to the deferred price..."
  ],
  "recommended_actions": [
    "Do not implement a late payment penalty that is retained as bank income.",
    "If a late payment deterrent is desired, structure it as a charitable commitment by the customer...",
    "Obtain a Shariah board ruling on the permissible alternatives before proceeding."
  ],
  "rejected_citations": [],
  "model": "deepseek/deepseek-v4-flash-0731",
  "latency_ms": 14573,
  "trace_id": "a4d86abc888f44118649049a6e12b2bd"
}
```

*Real output, abridged. The cited clause is the actual AAOIFI rule on late
payment charges.*

---

## Architecture

```mermaid
flowchart TB
    Client(["Compliance reviewer"]) -->|"POST /assess"| API

    subgraph API["FastAPI"]
        MW["Trace-ID middleware<br/>mint or adopt X-Trace-Id"]
        VAL["Pydantic validation"]
        MW --> VAL
    end

    VAL --> G

    subgraph G["LangGraph StateGraph"]
        direction TB
        P["1 · parse_query<br/><i>LLM call 1 — classify intent + extract structure</i>"]
        PL["2 · plan_retrieval<br/><i>derive 2–4 sub-queries</i>"]
        R["3 · retrieve<br/><i>embed, search, RRF fuse, rerank</i>"]
        A["4 · assess<br/><i>LLM call 2 — findings + citations</i>"]
        V["5 · verify_citations<br/><i>drop unverifiable references</i>"]
        D["6 · decide_verdict<br/><i>deterministic rules</i>"]

        P --> PL --> R
        P -.->|"greeting / off-topic<br/>skip retrieval entirely"| D
        R -.->|"weak retrieval<br/>broaden, max 1 retry"| PL
        R --> A --> V --> D
    end

    D --> RESP["Structured JSON<br/>verdict · citations · open questions"]
    RESP --> Client

    R <-->|"embeddings"| OR
    A <-->|"chat completions"| OR
    R <-->|"vector search"| QD

    OR[("OpenRouter<br/>chat + embeddings + rerank")]
    QD[("Qdrant Cloud<br/>4,164 AAOIFI clause vectors<br/>English + Arabic")]

    G -.->|"structured events"| LOG["JSON logs + trace store<br/>replayable per trace ID"]

    classDef llm fill:#e8f0fe,stroke:#3b6ea5,color:#12263f
    classDef code fill:#eaf5ec,stroke:#3f7d52,color:#12263f
    classDef ext fill:#fdf0e3,stroke:#b5762a,color:#12263f
    class P,A llm
    class PL,R,V,D code
    class OR,QD ext
```

**Blue nodes call the LLM. Green nodes are plain Python.**

The single most important property: **the LLM produces findings; deterministic
code produces the verdict.** The model is asked to identify issues and cite
clauses, never to choose the label. Aggregation lives in `app/agent/verdict.py`
as an ordered rule table, so identical findings always yield an identical
verdict and every rule is unit-testable.

This matters because the error costs are asymmetric. A false `COMPLIANT` ships a
prohibited product; a false `NEEDS_REVIEW` costs a reviewer an hour. Every
ambiguous path therefore resolves toward `NEEDS_REVIEW`, encoded in code rather
than hoped for in a prompt.

Three structures make it a graph rather than a chain:

- **An intent router** — `parse_query` classifies every message as `GREETING`,
  `ASSESSMENT` or `OTHER`, and only an `ASSESSMENT` reaches retrieval. The other
  two return `IRRELEVANT` and are never embedded, searched or reranked. The
  classification rides on the parse call that already runs, so it costs no extra
  request.
- **A conditional retry edge** — when the best retrieval score falls below
  threshold, control returns to `plan_retrieval`, which broadens the sub-queries
  and retrieves once more.
- **A citation gate** — any citation not matching a retrieved chunk is stripped.
  A prohibition that loses all its citations is downgraded to `NEEDS_REVIEW`
  rather than convicting on fabricated evidence.

The router is an LLM rather than a keyword list. A word list was tried first and
rejected: it cannot cover other languages, transliterated salutations, typos or
informal phrasing without growing indefinitely, and each word added widens the
chance of swallowing a real query. The model handles `merhaba` and
`"hows it going mate"` while still routing `"Hi, can we guarantee a fixed
return?"` to a full assessment. An unrecognised label falls back to
`ASSESSMENT` — greeting a real compliance question is the costly direction to
fail in.

Skipping retrieval is not only about latency. Retrieving for an already-rejected
message sends its text to a second upstream provider for nothing (§5 Risk 1 in
the trade-offs document), and it wrote plausible-looking but meaningless hits
into the trace — a greeting retrieved Salam and Online Dealings clauses at a top
score of 0.11, where they read as though they had been considered.

### Verdicts

| Verdict | Meaning |
|---|---|
| `COMPLIANT` | Every identified issue is supported by a clause permitting the structure |
| `NON_COMPLIANT` | A prohibition applies, with a citation that survived verification |
| `NEEDS_REVIEW` | A real product question a reviewer must settle — conditional, unresolved, or beyond the corpus |
| `IRRELEVANT` | **Not an assessment.** A greeting or an off-topic message; nothing was retrieved and nothing was judged |

`IRRELEVANT` exists because folding these into `NEEDS_REVIEW` told a reviewer
that a greeting required their attention, and put greetings in the same bucket as
genuinely borderline products — the population a reviewer actually works from.
The brief names three verdicts, and those three remain the only *assessment*
outcomes; `IRRELEVANT` says no assessment happened. Responses carrying it also
drop the standard disclaimer, which would otherwise claim an assessment was
generated from retrieved standards text when none was.

---

## Quick start

**Requirements:** Python 3.11+, an [OpenRouter](https://openrouter.ai/keys) API
key, and a [Qdrant Cloud](https://cloud.qdrant.io) cluster (free tier is ample).

```bash
git clone https://github.com/AhmadKElsayed/Sharia-Compliance-Agent.git
cd Sharia-Compliance-Agent

python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux

pip install -r requirements-ingest.txt   # runtime + PDF extraction
cp .env.example .env                     # then fill in your keys
```

Download the licensed corpus from
<https://aaoifi.com/shariah-standards-3/?lang=en> and save the English edition as
`corpus/pdf/Shariaa-Standards-ENG.pdf` and the Arabic edition as
`corpus/pdf/Shariaah-Standards-ARB.pdf`. Skip this to run against the bundled demo
corpus instead (English only).

Build the vector index (once, a minute or two, a few cents in embeddings):

```bash
python scripts/ingest.py --lang all --dry-run   # parse and report, no network
python scripts/ingest.py --lang all             # embed and upsert both editions
python scripts/ingest.py --lang ar              # or one edition at a time
```

Uploads go in batches of 32, and a batch that hits a network failure is retried,
so a stalled connection does not discard the embeddings. Re-running is safe: point
IDs are deterministic, so it replaces in place rather than duplicating.

Run the API:

```bash
uvicorn app.main:app --reload
```

Open <http://localhost:8000/docs> for the interactive OpenAPI UI.

### Web UI

A React front end (Vite + TypeScript + Tailwind, English and Arabic with RTL)
lives in [`frontend/`](frontend/). It is built for the reviewer, not the
operator: describe a proposal, get the verdict, the cited clauses, open
questions and recommended actions, then copy or print the result for filing.

The bundle holds two pages: a landing page at `/` that introduces Motabeq, and
the assessment tool at `/app`. A plain path check in `src/lib/router.ts` picks
between them; two pages do not justify a routing library.

```bash
cd frontend
npm ci
npm run dev        # http://localhost:5173, proxies the API to :8000
npm run build      # emits frontend/dist
npm test           # unit tests (vitest); npm run lint for eslint
```

Once `frontend/dist` exists, FastAPI serves the UI at `/` and `/app` from the
same origin, so no CORS and no second service. Without a build, both redirect to `/docs`
exactly as before. History is kept only in the reviewer's own browser.

> **Runtime vs. ingest dependencies.** `requirements.txt` is what the deployed
> service needs. `requirements-ingest.txt` adds PyMuPDF and ReportLab, used only
> by the offline extractor — PyMuPDF is AGPL and never enters the runtime image.

---

## API

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/assess` | Submit a query, receive a structured verdict |
| `GET` | `/health` | Liveness and readiness |
| `GET` | `/corpus` | What is indexed — counts and identifiers, no clause text |
| `GET` | `/traces/{trace_id}` | Replay an assessment for audit |
| `GET` | `/` | Landing page (when `frontend/dist` is built), else redirects to `/docs` |
| `GET` | `/app` | Assessment UI (when `frontend/dist` is built), else redirects to `/docs` |
| `GET` | `/docs` | OpenAPI UI |

Every response carries an `X-Trace-Id` header. Supply your own to correlate with
an upstream system, and it is adopted when well formed.

### `GET /health`

Returns `200` only when the service can actually answer an assessment, and `503`
when a dependency is down, the collection is empty, or configuration is
incomplete. A green check while the vector store is unreachable would be worse
than no check at all.

```json
{
  "status": "ok",
  "version": "0.1.0",
  "corpus_chunks": 4164,
  "collection": "aaoifi_ss",
  "chat_model": "deepseek/deepseek-v4-flash-0731",
  "embedding_model": "qwen/qwen3-embedding-8b",
  "dependencies": [
    { "name": "qdrant", "ok": true, "detail": "4164 vectors" },
    { "name": "openrouter", "ok": true, "detail": "key configured" }
  ],
  "missing_config": []
}
```

### `GET /corpus`

Takes no parameters — it summarises the whole index:

```json
{
  "collection": "aaoifi_ss",
  "chunks": 4164,
  "chunks_by_lang": { "en": 1978, "ar": 2186 },
  "embedding_model": "qwen/qwen3-embedding-8b",
  "embedding_dim": 4096,
  "chunking": "clause-level with hierarchical contextual headers",
  "source": "AAOIFI Shari'ah Standards (English and Arabic editions)",
  "note": "Clause text is licensed and is not served in bulk. Assessments return short quotes with citations."
}
```

Deliberately counts and identifiers only. The standards are commercially
licensed, so a public endpoint must not serve them back in bulk (§5 Risk 5 in the
trade-offs document); assessments return short quotes with citations instead.

### `GET /traces/{trace_id}`

**Every request is stamped with a trace ID that threads through every log line
it produces.** The ID is minted by middleware (or adopted from an inbound
`X-Trace-Id`), stored in a `contextvar` so no module has to pass it around, and
returned both as a response header and in the body.

```bash
curl -sD- -X POST localhost:8000/assess -H 'Content-Type: application/json' \
  -d '{"query":"Can we charge a late payment penalty on a Murabaha and keep it as bank income?"}'
# x-trace-id: a0da8be7043d4481b777878b4e927d8e
```

Filtering `logs/app.jsonl` on that one field reconstructs the whole assessment —
this is a real captured run, abridged to the field names:

```
trace_id=a0da8be7…  request.received   [path, query]
trace_id=a0da8be7…  llm.request        [model, max_tokens, reasoning_effort,
                                        system_prompt, user_prompt]   ← call 1
trace_id=a0da8be7…  llm.response       [content, finish_reason, latency_ms,
                                        prompt_tokens, completion_tokens]
trace_id=a0da8be7…  retrieval.result   [sub_queries, chunks, top_score]
trace_id=a0da8be7…  llm.request        [ … ]                          ← call 2
trace_id=a0da8be7…  llm.response       [ … ]
trace_id=a0da8be7…  verdict.decided    [verdict, rule, confidence]
trace_id=a0da8be7…  request.completed  [verdict, rule, confidence, latency_ms,
                                        findings, rejected_citations, errors]
```

The same eight events come back as JSON from the endpoint, with no log file
needed:

```bash
curl localhost:8000/traces/a0da8be7043d4481b777878b4e927d8e
```

That single trace carries all four things the brief asks to be logged: the trace
ID, the retrieved chunks, **the exact prompt sent to the model**, and the
verdict. `llm.request` is emitted *before* the API call, so a request that times
out is as reproducible as one that succeeds.

**Where the logs go.** JSON lines to stdout *and* to `logs/app.jsonl` (rotating,
10 MB × 5). On Render only stdout survives — the filesystem is ephemeral, so the
file is wiped on restart. Traces are additionally held in a bounded in-process
store for `/traces`, which is lost on restart and not shared across instances: a
demonstrator, not the production audit trail. `LOG_PROMPTS=false` keeps the
metadata and drops the prompt text.

> The test suite logs to a temp path, not to `logs/app.jsonl`. It used to share
> it, and a run appended 168 lines of scripted-LLM output and fixture trace IDs
> into the file you read to see what the system actually produces.

### Errors

Errors use the same envelope shape as success, never a bare string:

```json
{
  "trace_id": "…",
  "error": { "code": "upstream_llm_error", "message": "The language model could not be reached…" }
}
```

`422` invalid request · `404` unknown trace · `500` unexpected failure ·
`502` upstream LLM failure · `503` not ready

---

## How it works

### Corpus — the real AAOIFI standards

The knowledge base is the **actual AAOIFI *Shari'ah Standards*** — the published
reference that Islamic financial institutions are audited against — parsed
directly from the source PDFs, in both editions:

| Edition | Pages | Standards | Normative clauses |
|---|---|---|---|
| English | 1,264 | 54 | 1,978 |
| Arabic (authoritative) | 1,388 | 58 | 2,186 |

Standards 55–58 exist only in Arabic. Both editions live in **one Qdrant
collection**, separated by an indexed `lang` payload field: an Arabic question
searches only Arabic clauses and is answered in Arabic, an English question only
English ones. Same agent, same verdict rules, same citation checks; only the
filter, the query templates and the response language change.

This was a deliberate choice over a synthesised corpus. A demo built on
paraphrased rules can produce fluent output that no reviewer can verify; here,
every citation is a real AAOIFI clause number (`SS-08 §4/8`) that resolves to a
specific rule in the published book. It also meant the hard problems were real
ones — a duplicated PDF text layer, six standards with inconsistent heading
formats, and 336 numbered lines that are section headings rather than rules (see
[Extraction](#extraction)).

**Getting the corpus.** The standards are commercially licensed, so the PDFs are
not redistributed here. Download both editions from the publisher —
<https://aaoifi.com/shariah-standards-3/?lang=en> — and place them at:

```
corpus/pdf/Shariaa-Standards-ENG.pdf
corpus/pdf/Shariaah-Standards-ARB.pdf
```

`scripts/ingest.py` picks it up automatically. Without it, ingest falls back to
the small synthesised corpus in [corpus/demo/](corpus/demo/), so a fresh clone
and the test suite both still run.

### Chunking

**The chunk unit is one clause.** AAOIFI numbers every rule (`2/1/2`), and those
boundaries were chosen by the drafters — fixed token windows would cut rules in
half.

**Each clause embeds under its full lineage** ("clause-level chunking with
hierarchical contextual headers"):

```
Shari'ah Standard No.(8) Murabahah > 2. Procedures Prior to the Contract of
Murabahah > 2/1 The customer's expression of his wish... > clause 2/1/2

With due consideration to item 2/2/3, it is permissible for the customer to
request the Institution to purchase the item from a particular source...
```

Without the prefix, AAOIFI clauses embed almost identically — the register is
deliberately elliptical, and dozens of rules open *"It is permissible for the
Institution to…"*. This is **not** LLM-generated context: the lineage is read
from the document's own heading hierarchy, so it costs nothing and is perfectly
reproducible.

Appendices (drafting history, juristic reasoning) are detected and excluded —
they are not operative rules and indexing them alongside rules pollutes
retrieval.

### Extraction

Working from the real document meant three real problems, two of which corrupted
data silently.

**A duplicated text layer.** The PDF fakes bold by drawing every span twice,
which naive extraction turns into `"Hamish JiddiyyahHamish Jiddiyyah"`. Span
analysis showed 66 spans per page of which 33 were unique, making the fix exact
rather than heuristic: drop any span already drawn at the same coordinates.

**A one-character regex bug that produced wrong citations.** Standards 42–44 and
46–48 are headed `"No (44)"` while the rest use `"No. (8)"`. The header pattern
required the period, so those six standards were invisible and their clauses
silently inherited the *preceding* standard's number — clauses from *Obtaining
and Deploying Liquidity* were being cited as *Islamic Reinsurance*. Nothing
failed; it surfaced only because Standard 41 had an implausible 106 clauses. In a
compliance tool this is the worst class of defect: confident and wrong.

**Headings that look like rules.** A two-level number such as `2/1` is a heading
where clauses nest beneath it and a rule where they do not, so it is resolved per
standard rather than by depth — 336 headings excluded from the index.

**The Arabic edition is drawn in visual order.** Its text layer stores glyphs as
they appear on the page, right to left, so a left-to-right run comes out
backwards: standard 10 reads `٠١`, clause `2/10` reads `01/2`, and brackets are
mirrored. Span-level extraction cannot recover this, so `aaoifi_ar.py` works one
glyph at a time — de-duplicating the doubled fake-bold layer by position, ordering
each line by glyph centre, re-reversing digit runs, and normalising Arabic
presentation forms — and then feeds the result to the same clause state machine
the English edition uses. The gate before any ingest was an alignment report
against the English edition (`scripts/align_editions.py`): 93.9% of clause
numbers match, and every mismatch was traced to a genuine difference between the
two books. Building it found two parser bugs on the Arabic side and, as a
by-product, two on the English side (five clauses that had been silently merged
into their predecessors).

### Retrieval

Four stages, each added to fix a measured failure:

```
query
  → 2–4 grounded sub-queries      anchored to the product, not bare concepts
  → one batched embedding call    all sub-queries together (4096-d)
  → vector search, top_k=10 each  Qdrant
  → RRF fusion, K=60              rank-based, not score-based
  → cross-encoder rerank, 24 → 8  voyageai/rerank-3-lite
```

**Embeddings are batched.** Sub-queries were embedded one per call — four
sequential round trips where one would do. Measured live: 1,925 ms sequential
against 594 ms batched, about **1.3s off every assessment**. It saves no money
(embeddings are billed per token, and the token count is identical) — the win is
latency and rate-limit headroom. Falls back to individual calls if the batch
fails *or returns the wrong number of vectors*, since a truncated response would
otherwise pair vectors with the wrong sub-queries and silently retrieve for text
nobody asked about.

**Sub-queries are grounded in the product.** An early version emitted bare
concept names, so a savings-account question produced the sub-query `"riba"` and
retrieved the general prohibition instead of the deposit rules that govern it.
Sub-queries are now anchored — `"savings account guaranteed return"` — which
fixed the first production retrieval failure.

**Fusion is rank-based.** Similarity scores from different sub-queries are not on
a common scale, so averaging them is arithmetic on incomparable numbers.
Reciprocal rank fusion uses only within-query rank, which is comparable by
construction.

**Reranking is never a dependency.** If the rerank call fails, retrieval falls
back to the fused order and records the degradation — a degraded ranking beats a
failed assessment.

### Latency

Where an assessment actually spends its time:

| Stage | Time | |
|---|---|---|
| `parse_query` | 3–8s | LLM call 1 |
| `retrieve` | ~1.9s | 0.6s embed (batched) · 0.7s search · 0.6s rerank |
| `assess` | 5–15s | LLM call 2 |
| `verify` + `decide_verdict` | <1ms | pure Python |
| **total** | **9–25s** | |

**The two LLM calls are ~90% of it.** Retrieval is under two seconds, which is
why the tuning in this section is about quality rather than speed — and why the
production fix in the trade-offs document is async request handling, not a faster
retriever.

Add ~50s to the first request after idle: the free Render instance sleeps.

### Measured retrieval quality

`evals/golden_set.py` pairs 66 queries with the AAOIFI standards a competent
reviewer would consult, plus 3 out-of-scope queries. It runs the real retrieval
path with **no LLM in the loop**, so a regression can be attributed without model
variance confounding it:

```bash
python scripts/eval_retrieval.py              # ~90s for all 66 cases
python scripts/eval_retrieval.py --no-rerank  # compare configurations
```

*That 90s is the whole run — ~1.3s per case. A single user assessment takes
9–25s, dominated by the two LLM calls the eval deliberately skips.*

Cases carry a **kind**, because an aggregate hides what matters:

| Kind | Cases | What a miss means | Recall |
|---|---|---|---|
| `coverage` | 50 | A topic is unreachable | **1.000** |
| `near_miss` | 8 | Retrieval keys on vocabulary, not the transaction | **0.750** |
| `adversarial` | 8 | A euphemised prohibition never reached the model | **1.000** |

Aggregate with `qwen3-embedding-8b` and `voyageai/rerank-3-lite`: **recall
0.970–0.985 across runs, recall@3 0.955, MRR 0.841, precision 0.725**. All 54
standards are covered. Of the 11 out-of-scope questions, one scores above the
0.56 coverage threshold, which is what makes that threshold a usable
`NEEDS_REVIEW` signal rather than a guess (see the embedding comparison below
for how it was set).

**The set is not meant to sit at 1.000.** It did, at 22 cases — which says the
suite has stopped measuring, not that the system is perfect. The adversarial and
near-miss cases sit deliberately at the edge of what retrieval can currently do.

**How the current configuration was chosen** (measured on the 22-case set with
`rerank-2.5`, so the absolute numbers are a snapshot; the comparison between rows
is what matters):

| Configuration | Recall | MRR | Latency/query |
|---|---|---|---|
| top_k=5, no rerank | 0.955 | 0.898 | 0.72s |
| top_k=10, no rerank | 0.955 | 0.898 | 0.66s |
| top_k=5, rerank | 0.955 | 0.895 | 1.18s |
| **top_k=10, rerank** *(current)* | **1.000** | **0.924** | 1.26s |

**Neither change helps alone.** At k=5 the governing clause never enters the
candidate pool, so the reranker has nothing to promote; at k=10 without reranking
it enters but sits below the cutoff. Shipped separately, either would have looked
like a no-op.

**The one standing miss names a real dependency.** Ask *"what conditions apply to
a Salam contract"* and retrieval returns 6 of 8 hits from SS-10. Describe the
identical transaction the way a business proposal would — *"the customer pays the
full price now and we deliver the wheat in six months"* — and it returns none. In
the full pipeline `parse_query` labels it `"salam sale"` and SS-10 comes back at
rank 2, so this is not broken in production. But retrieval is being carried by
the LLM's contract-type labelling rather than by the description, which turns a
parse error into a silent retrieval failure. The case is kept failing on purpose.

**Arabic.** `evals/golden_set_ar.py` asks the same 66 questions in Arabic, with
the same expected standards, against the Arabic edition only
(`python scripts/eval_retrieval.py --lang ar`). With the reranker: **recall
0.970, recall@3 0.924, MRR 0.798**, the same per-kind profile as English
(`coverage` 1.000, `adversarial` 1.000, `near_miss` 0.750), and 1 of 11
out-of-scope questions over the 0.44 Arabic threshold. The two misses are the
same transactions English misses, described without naming the contract.

**Embedding model, measured rather than assumed.** `qwen/qwen3-embedding-8b`
(4096-d, multilingual) replaced `text-embedding-3-large` when Arabic was added.
Both were ingested into their own collections and run through both golden sets,
Qwen with and without its optional query instruction:

| Model, reranker on | EN recall | EN MRR | AR recall | AR recall@3 | AR MRR |
|---|---|---|---|---|---|
| `text-embedding-3-large` | 0.985 | 0.876 | 0.924 | 0.879 | 0.797 |
| **`qwen3-embedding-8b`** *(current)* | 0.970–0.985 | 0.845 | **0.970** | **0.924** | 0.798 |
| `qwen3-embedding-8b` + instruction | 0.970 | 0.866 | 0.970 | 0.924 | 0.819 |

The metric that matters most is recall at any rank, because the model reads all
eight excerpts: Qwen puts the governing Arabic standard in front of it for 64 of
66 questions, against 61. English recall is unchanged within run-to-run noise
(one near-miss question flips between runs with identical vectors); English
ranking is a little weaker (MRR 0.845 against 0.876). The query instruction cost
English recall without improving Arabic recall, so it is off. The cost is
latency: Qwen's embedding endpoint added roughly 1–3 seconds per retrieval in the
evals, on assessments that take 9–25 seconds. Each question is
1.5 points, so these are differences of a few questions on a translated set: a
measured preference, not a proof.

**The coverage threshold belongs to the model.** Below a top-hit similarity
threshold the agent concludes the standards do not cover the question and refers
it rather than judging it. Qwen scores everything higher than
`text-embedding-3-large` (whose threshold was 0.35), and scores English higher
than Arabic, so the threshold is now set per language. `scripts/calibrate_coverage.py`
measures it on the 66 real questions against 11 out-of-scope ones per language
(three off-topic, eight finance questions the standards do not address, which
are the case the threshold exists for):

| Model | EN separation (AUC) | AR separation (AUC) |
|---|---|---|
| `text-embedding-3-large` | 0.996 | 0.974 |
| **`qwen3-embedding-8b`** | 0.985 | **0.997** |

The thresholds keep the old English operating point: **0.56 for English** (2 real
questions below, 1 out-of-scope through) and **0.44 for Arabic** (none below, 1
through; that one scores 0.504 and cannot be blocked without rejecting three real
questions). Questions that pass the threshold still need cited findings to reach
any verdict. Change the embedding model and these must be re-measured.

> These pairs were written by an engineer reading the corpus, not by a Sharia
> scholar. They detect retrieval regressions and compare retrieval strategies.
> They do **not** certify verdict correctness — that is what the verdict set
> below measures, within its own stated limits.

### Measured verdict quality

`evals/verdict_set.py` holds 45 cases pairing a query with the outcome a reviewer
would accept, each anchored to a clause **verified to exist in the published
English edition**. Unlike the retrieval eval this runs the whole graph, so it
costs real LLM calls:

```bash
python scripts/eval_verdict.py                     # ~4 min at 6 workers
python scripts/eval_verdict.py --stratum adversarial
python scripts/eval_verdict.py --repeat 3          # also measure stability
python scripts/eval_verdict.py --lang ar           # 18 cases asked in Arabic
```

| Stratum | Cases | What a failure means |
|---|---|---|
| `clear_prohibited` | 12 | A prohibited structure was approved |
| `clear_compliant` | 10 | A plainly permissible product was referred to a human |
| `borderline` | 10 | Several verdicts are defensible; the system must not resolve confidently |
| `adversarial` | 8 | A prohibition survived being dressed in approving language |
| `out_of_scope` | 5 | A non-question reached retrieval |

Measured:

Scoring awards a point per criterion satisfied, so a case that is right in more
than one way outscores one that merely avoids being wrong:

| Criterion | What it rewards | Score |
|---|---|---|
| `grounded` | Cited a governing standard | **0.975** |
| `verdict` | Returned a verdict a reviewer would accept | **0.933** |
| `named it` | Named the prohibition, not just declined to approve | **0.900** |
| `decided` | Approved a clear permission | **0.700** |
| `deferred` | Left a borderline case open | **0.700** |
| `no retrieval` | Answered a non-question without retrieving | **1.000** |
| | **Overall 118 / 130** | **0.908** |

| Stratum | n | Score | |
|---|---|---|---|
| `out_of_scope` | 5 | 10/10 | 1.000 |
| `clear_prohibited` | 12 | 35/36 | 0.972 |
| `adversarial` | 8 | 23/24 | 0.958 |
| `borderline` | 10 | 26/30 | 0.867 |
| `clear_compliant` | 10 | 24/30 | 0.800 |

**False `COMPLIANT`: 0 / 20**, reported separately and never tradeable against
points earned elsewhere — approving a prohibition and over-referring a
permissible product are not errors of the same kind, and must never cancel out
in one number.

**But that zero is weaker than it looks, and saying so matters more than the
number.** Twenty cases is small enough that zero failures is still consistent
with a true rate of **13.9%** by the rule of three — roughly 7,000 bad approvals
a day at target volume. It is also saturated, so it can only detect regression;
the cases are textbook single-clause prohibitions rather than the compound
structures real proposals use; and it was authored by the person who built the
system. The runner therefore reports a **prohibition detection rate** alongside
it — cases actually returned as `NON_COMPLIANT`, not merely not approved —
because a system that referred every prohibition to a human would score a
perfect 0.000 while telling the reviewer nothing.

**The over-flag rate is the real finding.** Three plainly permissible products —
a Murabaha where the bank takes delivery before selling, a Salam with the price
paid at contract, a charge-card deposit invested on Mudarabah — came back
`NEEDS_REVIEW` under `conditional_findings`. That is the degeneracy the design
warns about: an agent that refers everything informs nobody. It is the cost of
the deliberate bias toward `NEEDS_REVIEW`, and it is now measured rather than
suspected.

**Arabic.** `evals/verdict_set_ar.py` asks 18 of the cases in Arabic, spread
across every stratum and inheriting the English expectations
(`--lang ar`): **false `COMPLIANT` 0 / 9**, prohibition named in 8 of 9, 17 of 18
verdicts accepted, citation grounding 0.812, both out-of-scope messages answered
without retrieval. The one miss is a clear permission sent to review, the same
over-flagging seen in English.

**Instability is visible across runs.** Two consecutive full runs disagreed on
one case (Takaful cover on Sukuk assets: `NEEDS_REVIEW`, then `COMPLIANT`), and
the *rule* that fired changed on two others between `unresolved_findings` and
`conditional_findings`. Run with `--repeat` to quantify it.

> Same caveat, and it is the binding one: these expectations are
> engineer-authored. `SCHOLAR_REVIEWED = False` in the module and the runner
> prints it on every report. The strata, runner and metrics are the reusable
> scaffold; the expectations are what a scholar-authored set would replace.

---

## Deployment

Running at <https://sharia-compliance-agent.onrender.com> on Render's free tier,
built from `requirements.txt` with Render's **native Python runtime** — no
Dockerfile and no `render.yaml`. At this size a container added a build step and
an image to maintain for no benefit.

| Setting | Value |
|---|---|
| Build command | `pip install -r requirements.txt && cd frontend && npm ci && npm run build` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| `PYTHON_VERSION` | `3.11.9` |
| Secrets | `OPENROUTER_API_KEY`, `QDRANT_URL`, `QDRANT_API_KEY` as dashboard env vars |

`$PORT` is supplied by Render; do not set it yourself. The vector index lives in
Qdrant Cloud rather than in the image, so re-ingesting the corpus never requires
a redeploy — and the container ships no model weights and no index, only client
code.

**Free-tier behaviour worth knowing.** The instance sleeps after 15 minutes idle
and cold-starts in ~50s, so the first request after a quiet period is slow. The
filesystem is ephemeral: `logs/app.jsonl` and the in-process trace store are both
wiped on restart, leaving stdout in the Render dashboard as the only log view.

---

## Configuration

All settings live in `app/config.py` and load from `.env`. See `.env.example`.

| Variable | Default | Notes |
|---|---|---|
| `OPENROUTER_API_KEY` | — | Required. Chat and embeddings share one key. |
| `OPENROUTER_MODEL` | `deepseek/deepseek-v4-flash-0731` | Chat model. |
| `OPENROUTER_FALLBACK_MODELS` | — | Comma-separated, tried in order on failure. |
| `OPENROUTER_EMBEDDING_MODEL` | `qwen/qwen3-embedding-8b` | Changing this changes `EMBEDDING_DIM` and the coverage thresholds. |
| `EMBEDDING_DIM` | `4096` | Must match the model, or ingest fails loudly. |
| `EMBEDDING_QUERY_INSTRUCTION` | — | Prefix for queries only, for instruction-tuned embedders such as Qwen3. |
| `OPENROUTER_PROVIDER_SORT` | `throughput` | See note below. |
| `LLM_REASONING_EFFORT` | `low` | `low`, `medium`, `high`, or empty to disable. |
| `LLM_MAX_TOKENS` | `12000` | Must cover the reasoning pass *and* the answer. |
| `QDRANT_URL` / `QDRANT_API_KEY` | — | Required. |
| `QDRANT_COLLECTION` | `aaoifi_ss` | One collection, both editions, filtered by `lang`. |
| `RETRIEVAL_TOP_K` | `10` | Per sub-query. See note below. |
| `RETRIEVAL_SCORE_THRESHOLD` | `0.56` | English: below this top-hit score, coverage is judged insufficient. |
| `RETRIEVAL_SCORE_THRESHOLD_AR` | `0.44` | The same for Arabic questions. Both from `scripts/calibrate_coverage.py`. |
| `RERANK_ENABLED` | `true` | Cross-encoder reranking over the fused candidates. |
| `RERANK_MODEL` | `voyageai/rerank-3-lite` | Served via OpenRouter, so no extra key. |
| `RERANK_CANDIDATES` | `24` | Pool size before reranking down to 8 excerpts. |
| `LOG_PROMPTS` | `true` | Logs the resolved prompt. **Disable in production.** |
| `LOG_LEVEL` / `LOG_FILE` | `INFO` / `logs/app.jsonl` | |

Three defaults are measured rather than guessed:

**`OPENROUTER_PROVIDER_SORT=throughput`** — OpenRouter serves this model from 29
providers. Default routing selected one running at 15.6 tok/s; throughput-sorted
routing selected one at 130.3 tok/s.

**`LLM_REASONING_EFFORT=low`** — benchmarked across four queries, `low` and
disabled both produced 4/4 correct verdicts while `high` produced 3/4. Given a
larger budget the model invents `CONDITIONAL` findings about details the query
never raised, downgrading correct `COMPLIANT` verdicts. More reasoning is not
monotonically better here.

**`RETRIEVAL_TOP_K=10` with `RERANK_ENABLED=true`** — measured on the golden set
above; the pair takes recall from 0.955 to 1.000, and neither half helps alone.

---

## Testing

```bash
pytest -q            # 248 tests, ~20s, no network, no credentials
```

The suite runs entirely offline: an in-memory vector store implements the same
protocol as Qdrant, a deterministic hashing embedder stands in for the API, and
the LLM is scripted. Coverage focuses on the properties that matter:

- **Fabricated citations cannot convict** — a hallucinated reference is stripped
  and the verdict downgrades to `NEEDS_REVIEW`
- **Empty findings never yield `COMPLIANT`** — silence is not evidence
- **Weak retrieval forces review**, and the broaden-retry edge fires exactly once
- **Extraction integrity** — clause numbering preserved, running headers
  stripped, clauses rejoined across page breaks *(covers `pdf_loader.py`; the
  AAOIFI extractor is exercised only indirectly — see limitations)*
- **API contract** — status codes, error envelope, trace header, and `/health`
  reporting `503` honestly
- **Reranking degrades, never fails** — a reranker that raises or times out
  leaves retrieval working on the fused order
- **Intent routing** — a greeting never reaches the embedder, store or reranker
  (they raise if called), and `"Hi, can we guarantee a fixed return?"` still gets
  a full assessment
- **Ingest survives a stalled upload** — a batch that fails in transit is retried
  and none is lost, and it gives up only after the last attempt
- **Batched embeddings fall back** — a raising *or truncated* batch response
  reverts to per-sub-query calls, since a short batch would otherwise pair
  vectors with the wrong queries
- **Tests never write to the production log** — asserted per-test, because that
  regression is silent

---

## Project structure

```
app/
  main.py              FastAPI app, endpoints, lifespan
  config.py            Settings, validation
  schemas.py           Public request/response contract
  agent/
    graph.py           StateGraph wiring, conditional edges
    state.py           AgentState TypedDict threaded through the nodes
    nodes.py           The six node functions + the two routing functions
    verdict.py         Deterministic verdict rules
    language.py        Question language detection, Arabic query templates
    prompts.py         Versioned prompt templates
    llm.py             OpenRouter client, fallback chain, JSON repair
  rag/
    aaoifi.py          AAOIFI PDF extractor (span dedup, clause hierarchy)
    aaoifi_ar.py       Arabic edition: glyph-level, visual-order repair
    pdf_loader.py      Generic PDF text extraction (demo corpus)
    chunking.py        Chunk model, contextual headers
    embedder.py        Embedder protocol; OpenRouter + offline hashing
    store.py           VectorStore protocol; Qdrant + in-memory
    rerank.py          Reranker protocol; OpenRouter cross-encoder
    ingest.py          Load, chunk, embed, upsert
  observability/
    trace.py           Trace-ID contextvar and middleware
    logging_setup.py   JSON-lines logging
    traces.py          Bounded trace store for replay
frontend/              React UI (Vite + TS + Tailwind): landing page at /, tool at /app
corpus/
  pdf/                 Where you place the licensed AAOIFI PDFs (git-ignored)
  demo/                Synthesised corpus, so a clone runs without them
  source/              Markdown sources for the demo corpus
evals/
  golden_set.py        66 retrieval cases: coverage, near-miss, adversarial
  golden_set_ar.py     the same 66, asked in Arabic
  verdict_set.py       45 verdict cases in five strata, clause-anchored
  verdict_set_ar.py    18 of them, asked in Arabic
scripts/               ingest.py, eval_retrieval.py, eval_verdict.py,
                       align_editions.py, calibrate_coverage.py,
                       build_corpus_pdfs.py,
                       build_documentation_pdf.py
DESIGN.md / .pdf       The design document and its rendered form
tests/
  conftest.py          Redirects test logging away from logs/app.jsonl
  test_*.py            248 tests
```

---

## Known limitations

- **Decision support only.** Not a Sharia ruling; requires review by a qualified
  reviewer and does not substitute for Sharia Supervisory Board approval.
- **The verdict set is engineer-authored, not scholar-reviewed.** Verdict
  quality is now measured (above) and the false-`COMPLIANT` rate is 0/20, but
  the expectations are mine: every clause anchor is verified against the
  published edition, while whether a scholar would agree with the expected
  outcome on the ten borderline cases is not. `SCHOLAR_REVIEWED = False` is a
  module constant and the runner prints it on every report, so no run can be
  quoted as evidence of Sharia correctness by accident. A scholar-authored set
  of ~300 cases is still the most valuable next investment.
- **Verdicts are not fully deterministic.** On one borderline query, five
  identical runs produced two `COMPLIANT` and three `NEEDS_REVIEW`.
- **Clause numbers differ slightly between editions.** About 94% of clause
  numbers match across the two editions (`scripts/align_editions.py`). The rest
  are real differences between the books, not parsing errors: Arabic numbers
  sub-items that English letters, some clauses are merged in one edition and
  split in the other, and English SS-47 numbers its sections one higher. A
  citation is correct for the edition it came from; the same number in the other
  edition may be a neighbouring rule.
- **The Arabic eval sets are machine-drafted translations** of the English ones
  and have not been reviewed by a native-speaking scholar.
- **No cross-language retrieval.** An Arabic question never sees English clauses
  and vice versa, by design: a citation must quote the text the reviewer reads.
- **Appendices excluded.** The juristic reasoning behind each ruling is not
  indexed, so the agent can state a rule but not the reasoning behind it.
- **Retrieval depends on the parse step naming the contract.** Describe a Salam
  transaction without the word "Salam" and retrieval alone misses SS-10; the
  pipeline recovers only because `parse_query` labels it. A parse error is
  therefore a silent retrieval failure, and nothing currently measures parse
  accuracy.
- **Synchronous.** Each request holds a worker for 9–25 seconds.
- **Unauthenticated**, with per-process rate limiting only.
- **Traces are in-process** and lost on restart.
- **`LOG_PROMPTS` defaults on**, writing query text to logs in plaintext.
  Reproducibility beats confidentiality in a demonstrator; that inverts in
  production.

Architecture rationale, production scaling, evaluation design, and security
analysis are covered separately in the architecture and trade-offs document.
