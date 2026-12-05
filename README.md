# Clinical Intake — Synthetic Workflow Lab

A local FastAPI prototype exploring structured intake documentation, deterministic interview state, privacy controls and safe browser rendering. **Use fictional data only.** It is not a medical device, clinical decision-support system, emergency triage service or clinician-monitored application.

The original Gemini-based prototype has been intentionally replaced with a reproducible, deterministic workflow. There is no model API, external speech processing, automatic clinical assessment, patient-name collection, transcript file or unauthenticated log-list endpoint. Session data lives in memory, expires after 30 minutes when requests arrive, and can be explicitly deleted. It is not an assurance of regulatory compliance.

## Run locally

```bash
python -m venv .venv
# Activate the environment, then:
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. The demo checks the browser origin, uses a high-entropy HttpOnly SameSite cookie, prevents cross-session reads and sends no-store headers. Do not expose it publicly or connect it to a real clinical system.

## Design

- Explicit fictional-data acknowledgment.
- Five structured questions and a draft using only submitted information; unasked findings remain unassessed.
- User-triggered stop message directs real emergencies to appropriate services; never claims a clinician was alerted.
- Browser renders responses as text, not injected HTML.
- Session isolation, expiry, delete endpoint, bounded inputs and serialized state transitions.

## Tests

```bash
pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

Before any clinical deployment: independent medical and privacy review, secure authentication and authorization, validated clinical workflows, consent and retention policies, threat modeling, monitoring, deployment security and regulatory assessment are required. Existing historical data or prior deployments are not removed by this change; review and securely delete or migrate them separately if appropriate.
