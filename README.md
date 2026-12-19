# AI Continuity

**Dependency concentration and fallback-readiness analysis for AI-enabled business processes.**

AI Continuity helps an operator inventory which business applications depend on which AI providers and models, identify critical dependencies without a configured fallback, and record whether an alternative has been validated.

The useful question is not simply *which model is in use?* It is:

> If this provider or model becomes unavailable, which business process is affected, what fallback exists, and has that fallback actually been tested?

## What is implemented

| Component | Current behaviour |
|---|---|
| Dependency model | Application, provider, model, business process, criticality, annual revenue exposure and fallback configuration. |
| Input validation | Required text normalization, bounded numeric exposure, enumerated criticality and fallback consistency checks. |
| Analysis engine | Deterministic findings for high/critical dependencies without a fallback, unvalidated fallbacks and high stated exposure. |
| API | FastAPI endpoints for health and dependency analysis. |
| Frontend | Next.js interface for entering a dependency inventory and reviewing findings. |
| CI | Backend pytest and compilation; frontend lint and production build. |

## The analysis model

The current continuity score starts at 100 and deducts fixed points for fallback-readiness conditions:

- Critical dependency without a configured fallback: 25 points.
- High-criticality dependency without a configured fallback: 15 points.
- Configured but unvalidated fallback: 10 points.

The score is clamped to [0, 100]. Operator-reported annual revenue exposure is surfaced as a separate impact finding; it does **not** change the continuity score. A larger stated business impact is not evidence that a provider is more likely to fail or that a fallback is less ready.

**Interpretation limit:** these weights are an initial heuristic, not statistically calibrated probabilities, a validated resilience measure, a financial-loss estimate or a substitute for business-impact analysis. Revenue exposure is operator-supplied and not independently verified. Multiple findings can refer to the same dependency. A score of 100 means only that the current rules found no configured fallback-readiness deductions; it does not establish resilience. Treat the score as a triage prompt until validated against incident and recovery evidence.

## Architecture

`Dependency inventory → Input validation → Deterministic analysis → Risk findings → Operator review`

- **API:** Python 3.12+, FastAPI and Pydantic.
- **Frontend:** Next.js, TypeScript and npm.
- **Core:** pure Python analysis function in `app/engine.py`.
- **Tests:** pytest for the backend; ESLint and production build for the frontend.
- **CI:** GitHub Actions runs backend tests/compilation and frontend lint/build.

The analysis engine is intentionally deterministic and does not call an LLM. It does not perform provider health checks, failover, live model routing or automated incident response.

## Run locally

### Backend

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install pytest httpx
python -m pytest -q
uvicorn app.main:app --reload
```

Health: `http://127.0.0.1:8000/api/health`  
Interactive API docs: `http://127.0.0.1:8000/docs`

### Frontend

```bash
cd frontend
cp .env.example .env.local
npm ci
npm run lint
npm run build
npm run dev
```

Set `NEXT_PUBLIC_API_URL` to the backend base URL in `.env.local`. It is public browser configuration; never place secrets there.

## Example API request

```bash
curl -X POST http://127.0.0.1:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "dependencies": [
      {
        "application": "Support assistant",
        "provider": "Provider A",
        "model": "Model X",
        "business_process": "Customer support",
        "annual_revenue_exposure": 250000,
        "criticality": "high",
        "fallback_provider": null,
        "fallback_validated": false
      }
    ]
  }'
```

## Research and product boundary

AI Continuity currently evaluates a manually supplied inventory. It does not discover dependencies automatically, verify fallback capacity, measure recovery-time objectives, test provider outages, calculate expected loss or establish regulatory compliance.

The next meaningful research step is to replace arbitrary score weights with a transparent, scenario-based model that separates:

1. Dependency criticality.
2. Provider concentration and correlated failure.
3. Fallback readiness and tested capacity.
4. Recovery time and recovery-point objectives.
5. Business impact under explicit outage scenarios.

A useful future benchmark should compare the model's risk ranking with documented outage exercises and observed recovery outcomes. Until then, the score remains heuristic.

## License and status

Evaluation-stage software. No independent security assessment, customer validation or production resilience certification is claimed.
