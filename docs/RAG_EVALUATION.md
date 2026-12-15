# RAG Evaluation: Methodology, Results, and Improvement Plan

This document describes the evaluation set and the measured state of the RAG pipeline. It is an engineering benchmark for comparing changes.

## Why Evaluate RAG?

A model's answer can sound convincing even when retrieval found the wrong passages. Looking only at the answer text does not reveal where a failure occurred: retrieval, context assembly, or generation. The evaluation therefore checks these stages separately:

1. **Retrieval:** Did the expected PDF pages appear near the top of the results?
2. **Context and generation:** Was the retrieved context useful, and was the answer grounded, relevant, correct, and complete?

The same labeled dataset can be run after changing chunking, embeddings, ranking, prompts, or models. Comparing runs helps identify regressions and check whether a change improves the intended part of the pipeline.

## Source Documents

The local PDFs used to build the evaluation corpus correspond to the following Czech laws. Page numbers in the dataset refer to pages in the downloaded PDFs, not to statutory section numbers.

| Local PDF | Public text | Main evaluation topics |
| --- | --- | --- |
| `Zákon 326_1999 Sb. (12.6.2026).pdf` | [Act No. 326/1999 Sb. — residence of foreign nationals](https://www.zakonyprolidi.cz/cs/1999-326) | Scope, family reunification, decision periods for study visas and employee cards, job loss, and supplementary documents |
| `Zákon 435_2004 Sb. (1.7.2026).pdf` | [Act No. 435/2004 Sb. — Employment](https://www.zakonyprolidi.cz/cs/2004-435) | The aim of employment policy and participants in employment-law relations |
| `Zákon 500_2004 Sb. (1.7.2025).pdf` | [Act No. 500/2004 Sb. — Administrative Procedure Code](https://www.zakonyprolidi.cz/cs/2004-500) | Duties of administrative authorities, processing without undue delay, and requests to supplement documents |

Questions, reference answers, expected pages, and answerability labels are in [`evals/dataset.json`](../evals/dataset.json). The dataset contains 32 cases in Czech, Russian, and English, including informal practical questions and three questions that cannot be answered from the indexed documents. The dataset is not evenly distributed across languages and laws.

## What Is Measured?

Each question goes through the application's retrieval and answer-generation pipeline. Search returns up to `k` chunks; metrics compare the unique `(filename, PDF page)` pairs represented by those chunks with `expected_sources`. Multiple chunks from the same page count as one source, but the current system does not fetch additional results after deduplication. Therefore, the number of unique pages may be lower than `k`, even though precision is divided by `k`. Cases without expected sources have no numeric retrieval metrics, but the LLM judge evaluates whether the system abstains appropriately.

| Metric | What it measures |
| --- | --- |
| `precision_at_k` | The fraction of the first `k` result positions that are expected relevant pages. |
| `recall_at_k` | The fraction of expected pages found among the sources represented in the top-`k` chunks. |
| `f1_at_k` | The harmonic mean of precision and recall. |
| `mrr` | How highly the first expected page is ranked. |
| `ndcg_at_k` | Ranking quality, with more credit for relevant pages near the top. |
| `hit_rate_at_k` | The proportion of answerable cases with at least one expected page in the first `k` results. |
| `context_precision` / `context_recall` | LLM-judge estimates of how relevant the context is and how well it covers facts in the reference answer. |
| `faithfulness` | The LLM judge's estimate of whether factual claims in the answer are supported by the supplied context. |
| `answer_relevance` | The LLM judge's estimate of how directly the answer addresses the question. |
| `correctness` / `completeness` | LLM-judge estimates of agreement with the reference answer and coverage of its key facts. |

Retrieval metrics are deterministic when the indexed database, configuration, and any rewritten query are unchanged. Context and answer scores are approximate estimates from Mistral; Mistral is also used to generate the answers in these runs. An LLM judge is not ground truth: using the same model for generation and evaluation can introduce shared biases. Review individual cases and manually inspect a sample before drawing conclusions about quality.

## Latest Measured Results

The reports are [`trial.json`](../evals/results/trial.json), [`trial-fixed.json`](../evals/results/trial-fixed.json), [`page-dedup.json`](../evals/results/page-dedup.json), [`hybrid-page-ranking.json`](../evals/results/hybrid-page-ranking.json), [`query-rewrite-off-full.json`](../evals/results/query-rewrite-off-full.json), the unrestricted page-aware candidate [`page-aware-union-cap-2-full.json`](../evals/results/page-aware-union-cap-2-full.json), and the section-protected candidate [`page-aware-explicit-section-preserved-full.json`](../evals/results/page-aware-explicit-section-preserved-full.json). Each contains the same 32 evaluation cases and uses `k=5`, maximum relevant cosine distance `0.6`, `paraphrase-multilingual-MiniLM-L12-v2`, Mistral for generation and judging, and 1,000-character chunks with 200-character overlap.

| Metric | Baseline<br>`trial.json` | Section fix<br>`trial-fixed.json` | Page dedup<br>`page-dedup.json` | Hybrid + page bonus<br>`hybrid-page-ranking.json` | Query rewriting off<br>`query-rewrite-off-full.json` | Page-aware cap 2<br>`page-aware-union-cap-2-full.json` | Section-protected page-aware<br>`page-aware-explicit-section-preserved-full.json` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Precision@5 | 0.083 | 0.097 | 0.110 | 0.117 | 0.110 | 0.124 | 0.124 |
| Recall@5 | 0.362 | 0.431 | 0.500 | 0.509 | 0.500 | 0.543 | 0.543 |
| F1@5 | 0.130 | 0.153 | 0.176 | 0.184 | 0.176 | 0.195 | 0.195 |
| MRR | 0.374 | 0.443 | 0.460 | 0.506 | 0.494 | 0.563 | 0.563 |
| NDCG@5 | 0.342 | 0.411 | 0.440 | 0.474 | 0.467 | 0.515 | 0.515 |
| Hit rate@5 | 0.414 | 0.483 | 0.552 | 0.586 | 0.552 | 0.621 | 0.621 |
| Context precision | 0.184 | 0.231 | 0.188 | 0.197 | 0.197 | 0.241 | 0.213 |
| Context recall | 0.200 | 0.270 | 0.219 | 0.223 | 0.250 | 0.284 | 0.247 |
| Faithfulness | 0.369 | 0.447 | 0.341 | 0.328 | 0.453 | 0.469 | 0.450 |
| Answer relevance | 0.516 | 0.541 | 0.416 | 0.409 | 0.550 | 0.681 | 0.631 |
| Correctness | 0.425 | 0.456 | 0.350 | 0.359 | 0.472 | 0.553 | 0.506 |
| Completeness | 0.238 | 0.288 | 0.228 | 0.231 | 0.284 | 0.328 | 0.306 |
| Full evaluation time (min) | 30 | 30 | 32 | 37.6 | 29.8 | 29.4 | 29.6 |

*The `page-dedup` duration is an approximate wall-clock estimate. Earlier reports did not record duration; new reports save total runtime as `config.elapsed_seconds`.

### Changes evaluated

- **Exact-section matching fix:** prevents `§ 1` from matching `§ 10`, `§ 175`, or `§ 1a`. It is included in the current application and improved all measured metrics over `trial.json`.
- **Gold-page audit:** on 2026-11-18, checked the expected labels against the three matching PDFs in the local database. All 10 distinct expected filename/page pairs had non-empty indexed text, and spot-checks matched the labeled topics. No labels were changed.
- **Page-deduplication experiment:** returned only the highest-ranked chunk per page. It improved retrieval metrics over `trial-fixed.json` (Recall@5 +0.069; Hit rate@5 +0.069) but reduced all context and answer-quality metrics. The experiment is recorded in `page-dedup.json`; the hard filter was not retained in the application.
- **Hybrid-ranking experiment:** combined normalized vector similarity and lexical coverage, prioritized exact section references, and added a small bonus for a previously unseen page. Retrieval improved over `trial-fixed.json` (Recall@5 +0.078; Hit rate@5 +0.103), but the regression gate failed for faithfulness, answer relevance, correctness, and completeness. The run took 2,257 seconds (37.6 minutes); this ranking change was not retained.
- **Multilingual/query-rewriting ablation:** compared the current multilingual embedding model with query rewriting enabled and disabled in [`query-rewrite-on-retrieval.json`](../evals/results/query-rewrite-on-retrieval.json), [`query-rewrite-off-retrieval.json`](../evals/results/query-rewrite-off-retrieval.json), and [`query-rewrite-off-full.json`](../evals/results/query-rewrite-off-full.json). In retrieval-only runs, disabling rewriting improved Recall@5 from 0.431 to 0.500, Hit rate@5 from 0.483 to 0.552, and MRR from 0.443 to 0.494; there were two additional hit cases and no hit losses. Recall improved for Czech (0.500 → 0.600) and English (0.225 → 0.325), and was unchanged for Russian (0.583). Retrieval-only elapsed time fell from 309.6 to 7.6 seconds. The full run without rewriting improved retrieval and aggregate faithfulness, relevance, and correctness versus `trial-fixed.json`, but context precision/recall fell (0.231 → 0.197 and 0.270 → 0.250), completeness was slightly lower (0.288 → 0.284), and the per-case regression gate failed. Manual review confirmed a judge false negative for `435-purpose-cs`: the retrieved § 1 passage contains the answer verbatim despite the judge's rationale. Query rewriting remains enabled by default; the ablation controls are for evaluation only.
- **E5 embedding candidate:** evaluated `intfloat/multilingual-e5-small` offline against the same 2,265 chunks; its 384 dimensions match the existing schema, but it requires `query: ` and `passage: ` prefixes. The full run without query rewriting is in [`multilingual-e5-small-full.json`](../evals/results/multilingual-e5-small-full.json), with retrieval-only metrics in [`multilingual-e5-small-retrieval.json`](../evals/results/multilingual-e5-small-retrieval.json). Compared with MiniLM without rewriting, E5 improved Recall@5 (0.500 → 0.681), Hit rate@5 (0.552 → 0.759), MRR (0.494 → 0.615), context precision/recall (0.197/0.250 → 0.378/0.438), faithfulness (0.453 → 0.566), answer relevance (0.550 → 0.781), correctness (0.472 → 0.600), and completeness (0.284 → 0.428). The full run took 30.6 minutes. However, the per-case regression gate failed: `326-family-reunification-cs` lost the chunk listing applicants under § 42a(1), `326-family-reunification-en` ranked § 42b/§ 42c above the needed § 42a context, and `student-visa-time-cs` returned an unrelated § 180e period instead of the expected decision period. These are substantive evidence/answer regressions despite the aggregate gains.
- **E5 plus query rewriting:** the retrieval-only comparison in [`multilingual-e5-small-rewrite-on-retrieval.json`](../evals/results/multilingual-e5-small-rewrite-on-retrieval.json) was worse than E5 without rewriting: Recall@5 fell from 0.681 to 0.543, Hit rate@5 from 0.759 to 0.621, and MRR from 0.615 to 0.529. It lost four hit cases and gained none; English hit rate fell from 0.800 to 0.500, while Czech was unchanged and Russian fell from 0.778 to 0.667. Query evaluation took 300 seconds rather than 3.8 seconds. No full generation/judge run was warranted for this weaker combination.
- **Page-aware ranking candidate:** retrieval-only results are in [`page-aware-union-cap-2-retrieval.json`](../evals/results/page-aware-union-cap-2-retrieval.json), and the full run is in [`page-aware-union-cap-2-full.json`](../evals/results/page-aware-union-cap-2-full.json). The candidate reranked the current vector top-25 plus current search top-5 by exact-section match, then vector distance, and selected at most two chunks per page before backfilling. Against MiniLM with rewriting off, Recall@5 improved from 0.500 to 0.543 and Hit rate@5 from 0.552 to 0.621, with two new hit cases and no hit losses. All aggregate answer metrics also increased; the full run took 29.4 minutes. However, the candidate caused real per-case evidence losses: `326-family-reunification-en` dropped a needed page-18 chunk and omitted an applicant category; `435-participants-cs` lost supporting detail from a third page-2 chunk and returned an incomplete list. The `500-public-service-en` judge regression appears inconsistent with its near-equivalent answer, and `absent-statistics-ru` is another judge false negative because the candidate correctly abstains. Despite strong aggregate results, the two substantive regressions fail the per-case gate. This was an offline experiment only; the application ranking and database were not changed.
- **Section-protected page-aware ranking:** reports are [`page-aware-explicit-section-preserved-retrieval.json`](../evals/results/page-aware-explicit-section-preserved-retrieval.json) and [`page-aware-explicit-section-preserved-full.json`](../evals/results/page-aware-explicit-section-preserved-full.json). It leaves current ranking unchanged for questions with an explicit `§` or `Section` reference, and applies the two-chunk page cap otherwise. All 17 explicit-section cases have the same retrieval results as the baseline. For the other 15 cases, Recall@5 rose from 0.042 to 0.146 and hit rate from 0.167 to 0.333: two new hits (`student-visa-time-cs`, `supplement-documents-cs`) and no hit losses. Overall Recall@5 rose 0.500 → 0.543 and hit rate 0.552 → 0.621. In the full run, context precision, relevance, correctness, and completeness improved; context recall (0.250 → 0.247) and faithfulness (0.453 → 0.450) were nearly flat/slightly lower. A per-case context-recall drop for `326-family-reunification-en` occurred despite identical retrieved pages and chunks, and answer generation omitted a category; this highlights generation variability and remains a manual-review item. The `absent-statistics-ru` faithfulness score is a judge false negative: the answer correctly abstains. The guarded selector is now implemented; embeddings and database contents were not changed.
- **Multilingual cross-encoder reranker:** offline reports are [`cross-encoder-mmarco-page-aware-retrieval.json`](../evals/results/cross-encoder-mmarco-page-aware-retrieval.json) and [`cross-encoder-mmarco-page-aware-full.json`](../evals/results/cross-encoder-mmarco-page-aware-full.json). The experiment used `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` on CPU to rerank vector top-50 plus the current page-aware top-5, kept the page cap at two, bypassed reranking for explicit section questions, and disabled query rewriting to match the guarded baseline. Against the guarded baseline, Recall@5 rose 0.543 → 0.578, hit rate 0.621 → 0.655, and NDCG 0.515 → 0.534, with one new hit (`employee-card-time-cs`) and no lost hit cases. However, MRR fell 0.563 → 0.546. In `supplement-documents-ru` and `supplement-documents-en`, the expected page 151 moved from rank 1 to rank 4; each case's MRR fell from 1.0 to 0.25. Full-run answer metrics changed only modestly: context precision 0.213 → 0.216, context recall 0.247 → 0.275, faithfulness 0.450 → 0.478, relevance 0.631 → 0.644, correctness 0.506 → 0.513, and completeness 0.306 → 0.309. These judge scores are approximate and the run is not sufficient to offset the ranking regression. Retrieval took 25.2 seconds after a 176.8-second model load; the full run took 1,828.9 seconds (30.5 minutes). The candidate was not added to application code; keep the existing selector and proceed to parameter tuning.
- **`k` parameter sweep:** retrieval-only reports for `k=3`, `5`, and `8` are [`guarded-page-aware-k3-retrieval.json`](../evals/results/guarded-page-aware-k3-retrieval.json), [`guarded-page-aware-k5-retrieval.json`](../evals/results/guarded-page-aware-k5-retrieval.json), and [`guarded-page-aware-k8-retrieval.json`](../evals/results/guarded-page-aware-k8-retrieval.json). All three returned the same expected-page coverage and ranking (Recall 0.543, hit rate 0.621, MRR 0.563); `k=8` added no retrieval hits. The full `k=3` run is [`guarded-page-aware-k3-full.json`](../evals/results/guarded-page-aware-k3-full.json): aggregate context precision/recall and answer scores all rose versus the `k=5` guarded baseline, but the shorter context caused substantive per-case regressions. In `326-family-reunification-cs`, it omitted applicant categories; in `435-participants-cs`, it returned an incomplete participant list; and in employee-card-time cases it confused the card's validity period with the time to decide an application. Keep `k=5`; the aggregate gains do not pass the per-case evidence gate.
- **Distance-threshold sweep:** compared the existing `0.6` threshold report with [`guarded-page-aware-threshold-0-5-retrieval.json`](../evals/results/guarded-page-aware-threshold-0-5-retrieval.json) and [`guarded-page-aware-threshold-0-7-retrieval.json`](../evals/results/guarded-page-aware-threshold-0-7-retrieval.json). Retrieval ranks are unchanged because the threshold filters context after ranking. Page-level expected-source coverage in the context was also unchanged at 18 of 29 answerable cases (0.474 recall); average context size ranged from 4.25 chunks at `0.5`, to 4.56 at `0.6`, and 4.69 at `0.7`. This proxy shows no added expected-page coverage; answer quality was not fully evaluated for these threshold candidates, so retain `0.6`.

### Conclusions

- **Retrieval remains the main bottleneck:** with the current guarded page-aware selector, Recall@5 is 0.543 and the expected page is absent from the top five in 11 of 29 answerable cases.
- **Higher page coverage alone is not enough:** `page-dedup.json` raises Recall@5 to 0.500, but faithfulness falls from 0.447 to 0.341 and correctness from 0.456 to 0.350. For example, `435-purpose-cs` retrieves page 1 but misses the chunk containing the answer in § 1; `326-family-reunification-cs` loses supporting details from other chunks on page 18.
- **The hybrid candidate also needs more work:** it found the expected page in three additional cases and lost none, but answer-quality scores fell versus `trial-fixed.json` (faithfulness 0.447 → 0.328; correctness 0.456 → 0.359). Per-case inspection found a judge false negative for `435-purpose-cs` even though the answer and retrieved § 1 chunk contained the expected fact; `326-family-reunification-en` did lose supporting evidence. Review retrieved chunk IDs and text alongside judge scores before another tuning pass.
- **The current application keeps MiniLM, the exact-section fix, the guarded page-aware selector, and the existing query-rewriting default.** Hard page deduplication, unrestricted page-aware ranking, the tested hybrid score, E5, and the tested cross-encoder are not retained. The cross-encoder improved recall and NDCG but lowered MRR, including moving the expected page 151 to rank 4 in two cases; its modest judge-score gains do not clear that regression. Disabling rewriting is not adopted as the default because earlier full-run context metrics and per-case scores regressed despite better aggregate retrieval. Database vectors remain unchanged. Further retrieval work should focus on English and Russian misses and on repeatable, human-reviewed answer-quality checks.
- **Failures span languages and topics.** E5 without rewriting improved aggregate cross-language metrics, but family-reunification and visa-period evidence still regressed. Several questions about visa and employee-card decision periods miss their expected pages; continue investigating these cases while protecting answer-supporting chunks.
- **Scores need cautious interpretation:** Mistral both generates and judges answers, and the 32-case dataset is small and uneven. Three unanswerable cases have no expected source page, so their retrieval metrics are undefined. Review per-case results and manually inspect legal answers before treating judge scores as ground truth.

## Improvement Plan and Expected Impact

Work from retrieval toward generation so prompt changes do not mask missing evidence.

| Priority | Planned change | Expected impact | How to verify |
| --- | --- | --- | --- |
| 1 | Audit dataset labels, page numbers, and indexed chunks against the exact PDFs; inspect failed cases and the text actually retrieved. Correct any inaccurate labels or page attribution before changing ranking. **Completed for the currently indexed PDF versions; see Changes evaluated.** | More trustworthy recall/precision measurements and correct page citations. | Recheck when source PDF versions or dataset labels change. |
| 2 | **Guarded page-aware selector implemented and evaluated on 2026-12-15.** It preserves the previous result order for explicit section references and applies page diversity only to other questions. It adds two retrieval hits without hit losses, while English recall remains a known weakness and answer-quality scores are mixed. | Improve retrieval coverage while maintaining context precision/recall and faithfulness; avoid displacing chunks needed for legal conditions and categories. | Continue reviewing English/Russian misses, repeat stochastic answer checks for material regressions, and require no lost retrieval hits. |
| 3 | Evaluate multilingual retrieval separately from query rewriting. **Completed on 2026-11-26:** E5 without rewriting substantially improved aggregate metrics, but manual review found answer-support regressions; E5 with rewriting reduced retrieval quality and added latency. Keep MiniLM in production until the regressions are resolved. | Improve cross-language recall and reduce costly or unreliable Ollama translation calls without losing answer-supporting evidence. | Record model and translation settings; compare metrics by language, inspect per-case chunk evidence, and measure end-to-end latency. |
| 4 | **Evaluated; candidate not promoted.** The multilingual cross-encoder improved recall and NDCG but reduced MRR and pushed expected evidence down in two cases. | Improve ranking of relevant passages without displacing answer-supporting evidence or adding unacceptable latency. | Retrieval-only and full-run reports are recorded in Changes evaluated; retain the current selector. |
| 5 | Tune chunk boundaries, `k`, the distance threshold, page diversity, and context size using the evaluation set. **Partially evaluated:** `k=3` failed the per-case evidence gate, `k=8` added no retrieval coverage, and threshold 0.5/0.7 added no page-level context coverage. Keep `k=5` and distance 0.6; chunk-boundary/overlap tuning remains next and requires re-indexing. | Improve context precision/recall and reduce unsupported answers, while balancing coverage, noise, and latency. | Change one parameter group at a time; use retrieval-only screening, then full answer evaluation and per-case evidence review for promising candidates. |
| 6 | After retrieval improves, refine the answer prompt to require context-grounded claims, cautious abstention when evidence is missing, and clear source references. | Improve faithfulness, correctness, and answer relevance; a prompt cannot compensate for missing retrieved evidence. | Manually review legal answers and abstentions, including conditions and exceptions. |
| 7 | Calibrate the LLM judge against human labels and, if practical, use an independent judge model. Expand and balance the golden set. | Increase confidence in generation-quality measurements and broaden regression coverage; this does not directly improve application answers. | Track judge-human agreement and keep some cases as a stable holdout set. |

## Re-running the Evaluation

Start PostgreSQL, ensure the exact versions of all three PDFs are indexed, and verify that Ollama is available. Save each new report under a different name rather than overwriting earlier runs:

Compare retrieval with query rewriting enabled and disabled before spending time on answer generation and judging:

```powershell
uv run python -m app.evaluate `
  --dataset evals/dataset.json `
  --output evals/results/query-rewrite-on-retrieval.json `
  --retrieval-only `
  --k 5

uv run python -m app.evaluate `
  --dataset evals/dataset.json `
  --output evals/results/query-rewrite-off-retrieval.json `
  --retrieval-only `
  --disable-query-rewriting `
  --k 5
```

Retrieval-only reports leave answer-quality metrics as `null`. The evaluator records whether query rewriting was enabled, whether the run was retrieval-only, and total elapsed seconds in each report's `config`. Use the full evaluation below to assess answer-quality effects before changing the application's default behavior.

```powershell
$env:OLLAMA_TIMEOUT = "600"
uv run python -m app.evaluate `
  --dataset evals/dataset.json `
  --output evals/results/candidate.json `
  --k 5
```
