# What Just Happened? - a time-aware news explainer (RAG)

Ask about any news event and get a short, cited brief that separates what is confirmed from what is disputed or still developing. Answers are built only from retrieved articles, so every claim points back to a source you can open.

The app indexes 23 RSS feeds from 13 publishers (BBC, The Guardian, NPR, Deutsche Welle, Al Jazeera, The Hindu, Times of India, Hindustan Times, The Indian Express, NDTV, Economic Times, Livemint, Scroll.in) into a local vector database. When the archive has little on a topic, it fetches live headlines from Google News and indexes them too.

<!--
Screenshots: save images in docs/screenshots/ and uncomment.
![Front page](docs/screenshots/front-page.png)
![Story explainer](docs/screenshots/explainer.png)
-->

## Features

- **Hybrid retrieval.** Dense semantic search (BGE) and BM25 keyword search run together and are merged with Reciprocal Rank Fusion inside Qdrant, so both paraphrased questions and exact names or codes (for example `H5N1`) are found.
- **Recency-aware ranking.** The fused score is multiplied by `exp(-lambda * days_old)`. Lambda is a slider in the UI (0 turns the boost off).
- **Cited briefs.** Gemini writes Executive Summary, Key Facts, Unclear or Disputed, Timeline, and How Coverage Differs sections. Citations like `[Source 3]` are checked, and the app warns when a citation points to a source that was not retrieved.
- **Corroboration badge.** Shows how many distinct publishers back a story: 3 or more is green, 2 is amber, 1 is red.
- **Compare Outlets.** Pick two publishers and a topic to see shared facts, framing differences, omissions and tone, next to the excerpts they are based on.
- **Entity Map.** Named people, organisations and places from the archive, linked when they appear in the same article (spaCy NER, interactive graph).
- **Live fallback.** If fewer than two retrieved chunks cover at least half of the query terms, the app fetches Google News results and searches again. Live results stay searchable for 7 days, are never shown on the Front Page, and are removed at the next ingestion run.

## Architecture

```mermaid
flowchart LR
    RSS[RSS feeds] --> ING[ingest.py<br/>scrape, chunk, embed]
    GN[Google News RSS<br/>live fallback] --> ING
    ING --> QD[(Qdrant<br/>dense + BM25 vectors)]
    UI[Streamlit pages] --> RAG[rag.py<br/>hybrid retrieve + recency decay]
    RAG <--> QD
    RAG -- weak local match --> ING
    RAG --> LLM[llm.py<br/>Gemini]
    LLM --> UI
```

**Ingestion** (`ingest.py`): downloads each feed with a timeout, skips URLs already stored, downloads article pages in parallel and politely (trafilatura, falling back to the RSS summary; see Scraping etiquette), splits text into chunks of about 200 words with 30 words of overlap, embeds each chunk with `BAAI/bge-small-en-v1.5` (dense) and `Qdrant/bm25` (sparse) through FastEmbed on CPU, and upserts into an embedded Qdrant collection. Point IDs are derived from the URL and chunk number, so re-ingesting is safe. Each stored chunk keeps its `source` (publisher), `feed`, category, publication time and text.

**Retrieval** (`rag.py`): dense and sparse prefetches are fused with RRF, then each result is multiplied by the recency factor, limited to two chunks per article for variety, and scored for how many query terms it contains.

**Generation** (`llm.py`): one wrapper around the Gemini API with a system instruction that treats article text as data, a request timeout, automatic retries on rate limits and server errors, and readable error messages. Temperature is left at the default, as Google recommends for Gemini 3 models.

**Publishers vs feeds** (`publishers.py`): several feeds can belong to one outlet, and Google News spells outlet names many ways. Names are normalised so each outlet is counted once.

## Project structure

```
app.py                 navigation, theme, API key and model selection
views/                 front_page.py, explainer.py, compare.py, entities.py
rag.py                 retrieval, prompt building, citation check
ingest.py              feeds, scraping, chunking, embedding, live fetch
scraping.py            robots.txt, user agent and per-site delay
llm.py                 Gemini wrapper
shared.py              cached engine, article list, clustering, helpers
publishers.py          outlet name normalisation
styles.py              design system and HTML helpers
config.py              models, limits, paths, ADMIN_MODE flag
.env.example           local settings template (ADMIN_MODE=1)
feeds.json             feed list (name, publisher, url, category)
check_feeds.py         tests every feed URL
migrate_publishers.py  one-time migration for older archives
eval_retrieval.py      retrieval evaluation
eval_data/             frozen evaluation fixture
tests/                 pytest suite
```

## Setup

Requires Python 3.12.

```bash
git clone https://github.com/BhagatShubhangi/news-explainer.git
cd news-explainer
python -m venv .venv
source .venv/bin/activate        # Windows (Git Bash): source .venv/Scripts/activate
pip install -r requirements.txt

python check_feeds.py            # optional: confirm the feeds work
python ingest.py                 # builds qdrant_db/ (takes a few minutes the first time)
python -m streamlit run app.py
```

Paste a free Gemini API key into the sidebar to generate briefs. Without a key, retrieval, source previews and the timeline still work. The key is held in your browser session only and is never read from the server environment.

Re-run `python ingest.py` to pull new articles. The **Refresh All Feeds** sidebar button is hidden by default so visitors cannot start long jobs; to show it on your own machine, copy `.env.example` to `.env` (it sets `ADMIN_MODE=1`). Stop the app before running the ingest script, because the embedded database allows only one process at a time.

## Evaluation

`python eval_retrieval.py` indexes a small frozen fixture of 28 synthetic articles into a temporary database and runs 23 queries in four groups: exact keywords, paraphrases, recency (an older and a newer article cover the same story), and mixed. It compares dense only, BM25 only, hybrid RRF, and hybrid with recency decay, and reports Recall@5, MRR and Hit@1 overall and per group. Results are saved to `eval_results.json`.

The fixture is synthetic on purpose, so the results are repeatable and say nothing about live news quality. It tests the retrieval design, not the Gemini answers.

### Results (21 December 2026, k=5, recency decay 0.05, 23 queries)

```
method            Recall@5     MRR   Hit@1
dense only           1.000   0.978   0.957
sparse only          1.000   0.902   0.826
hybrid               1.000   0.935   0.870
hybrid + decay       1.000   1.000   1.000

Recency queries (4), Hit@1: is the newest article ranked first?
  dense only      0.750
  sparse only     0.250
  hybrid          0.250
  hybrid + decay  1.000
```

How to read this honestly:

- **Recency decay works as designed.** When an older and a newer article cover the same story, plain hybrid ranks the newest one first for 1 of 4 queries; with decay it does so for all 4. The sample is small (4 queries).
- **The fixture is too easy to separate the rankers on recall.** Every method reaches Recall@5 of 1.0 on 28 documents, and dense-only is within one query of hybrid on MRR, so no ranker can be declared better from this set. Treat these numbers as a sanity check of the pipeline, not a benchmark. A larger corpus with more near-duplicate distractors would be the next step.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The suite covers date parsing, chunking, publisher normalisation, link safety, citation checking, clustering, the Gemini error handling, feed configuration, and a full run of the evaluation harness with stand-in embedders. It runs on every push through GitHub Actions.

## Scraping etiquette

Page downloads identify themselves as `NewsExplainerBot`, read each site's `robots.txt` once and honour it (including `Crawl-delay`), and wait at least 0.5 seconds between requests to the same site. If a site disallows a page, or its `robots.txt` cannot be read, the page is not downloaded and the short RSS summary is used instead, so some outlets contribute less text. Each ingestion run logs how many pages were downloaded and how many were skipped.

Scraped text is stored locally only to power search, and the app shows short excerpts with a link to the original. Publishers' terms of use differ, so check them before publishing an archive or deploying this publicly.

## Privacy and disclaimer

The footer of every page states that summaries are AI-generated and can be wrong, that a question and its matching article excerpts are sent to Google's Gemini API (with the reader's own key) and, when live search is on, to Google News, and that articles belong to their publishers. The API key is kept in session memory only.

## Configuration

Limits live in `config.py`: models, `MAX_ARTICLES_PER_FEED`, `SCRAPE_WORKERS`, timeouts, `RESPECT_ROBOTS`, `SCRAPE_DOMAIN_DELAY_S`, and live-search size. Add or remove feeds in `feeds.json` (each needs `name`, `publisher`, `url`, `category`) and check them with `python check_feeds.py`.

## Known limitations

- Live Google News results contain only the headline and a short snippet, because Google News links are redirects that are not scraped. Briefs that rely on them rest on thinner evidence.
- Scraped article text is stored locally for retrieval. Check each publisher's terms before publishing an archive or deploying publicly.
- Outlet comparisons and the "How Coverage Differs" section are model judgements over a handful of excerpts. Read them next to the quoted passages.
- Entity extraction does not merge variants such as "Trump" and "Donald Trump".
- The local Qdrant database allows one process at a time and is meant for a single-user setup.
