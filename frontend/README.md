# RAG Evaluation Lab — Dashboard

A production-looking Next.js dashboard for the **RAG Evaluation Lab** FastAPI backend.
It visualizes golden-question evaluation runs — hit rate, groundedness, citation
coverage — plus strategy comparison, a CI regression gate, a failure-taxonomy
breakdown, and an ingest/query playground.

Built with Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS, lucide-react,
and recharts.

## Pages

| Route            | What it shows                                                                 | Backend endpoint(s)            |
| ---------------- | ----------------------------------------------------------------------------- | ------------------------------ |
| `/`              | Overview: run count, avg hit rate, total cost, latest gate, hit-rate trend    | `GET /eval/results`            |
| `/runs`          | Eval-runs list with metric badges + a **Run eval** trigger                    | `GET /eval/results`, `POST /eval/run` |
| `/runs/[runId]`  | Run detail: per-question metrics, bar + radar charts, gate, failure taxonomy  | `GET /eval/results/{run_id}`   |
| `/compare`       | Strategy comparison, winner highlighted, per-metric deltas, radar overlay     | `GET /eval/compare`            |
| `/gate`          | CI regression gate status (PASS/FAIL) vs. the saved baseline                  | `GET /eval/results`, `GET /eval/results/{id}` |
| `/failures`      | Failure-taxonomy breakdown with the questions behind each failure mode        | `GET /eval/results/{id}`       |
| `/playground`    | Ingest documents and run grounded queries                                     | `POST /ingest`, `POST /query`  |

> The CI gate and failure taxonomy are derived **client-side** from a run's payload
> (the backend exposes the gate logic in `rag_lab.gate` and the per-question judges in
> the run payload, but not as dedicated HTTP endpoints). The gate math mirrors
> `rag_lab.gate.check_regression` exactly (regress when `current < baseline - threshold`,
> default threshold 5%); the baseline is `datasets/baseline_metrics.json`.

## Demo mode (works with NO backend)

Every view is fully explorable offline. The typed API client in `src/lib/api.ts`:

1. Targets the live API first (`NEXT_PUBLIC_API_URL`, default `http://localhost:8000`).
2. On any network / timeout / CORS failure, transparently falls back to the bundled
   mock-data module (`src/lib/mockData.ts`), whose shapes mirror the real FastAPI
   responses exactly.
3. Flips a global flag that drives a visible indicator in the top bar:
   **🟢 Live API** when connected, **🟡 Demo mode** when serving bundled data.

A genuine backend error (HTTP 4xx/5xx, e.g. a 404 for a missing run) is surfaced as a
real error state rather than masked by demo data.

This makes the dashboard showcase-ready and testable with no server, database, or API
keys.

## Getting started

```bash
cd frontend
npm install
npm run dev          # http://localhost:3000  (runs in demo mode if no API is up)
```

Point it at a running backend by setting the API URL:

```bash
# frontend/.env.local
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Start the backend (from the repo root) with:

```bash
uvicorn rag_lab.main:app --reload   # offline-first: no DB / Redis / keys required
```

### Environment variables

| Variable              | Default                 | Purpose                                  |
| --------------------- | ----------------------- | ---------------------------------------- |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Base URL of the FastAPI backend.         |

See `.env.example`.

## Scripts

```bash
npm run dev        # dev server
npm run build      # production build
npm start          # serve the production build
npm test           # Vitest component/unit tests (pass with no backend)
npm run test:e2e   # Playwright smoke E2E (navigates the demo-mode UI)
```

## Testing

- **Component / unit tests** — Vitest + @testing-library/react + jsdom. They render
  components against the bundled mock data and assert content, so they pass with **no
  backend**. The API-client test stubs `fetch` to verify the demo-mode fallback and the
  live-success path.
- **E2E** — a Playwright smoke spec (`e2e/smoke.spec.ts`) navigates the whole demo-mode
  UI (overview → runs → run detail → compare → gate → playground). Authoring is
  committed; running it requires Playwright browsers (`npx playwright install`).

## Docker

The repo's root `docker-compose.yml` includes a `web` service (this dashboard) alongside
`api`, `postgres`, and `redis`:

```bash
docker compose up web        # builds the dev image and serves on :3000
```
