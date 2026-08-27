# Campus Recycling Tracker

Campus Recycling Tracker is a runnable campus recycling loop demo. It connects a student's submission with a collection point, an AI-assisted classification result, a traceable batch, a reuse-side claim, and a finished-product feedback record.

This repository is presented as a portfolio project. It documents the implemented workflow and engineering decisions without claiming production deployment, model accuracy, user counts, or verified environmental impact.

## What problem it addresses

Campus recycling often stops at the collection bin: the person who contributes an item cannot see where it goes, while reuse groups have no shared queue of available material. This demo makes the hand-off visible and testable.

### Typical workflow

1. Choose a waste category and a campus collection point.
2. Upload a photo; the service returns an AI-assisted category, condition, confidence, and suggested route.
3. Confirm the submission with the point QR code and browser location.
4. Aggregate submissions into a date/category/point batch.
5. A reuse group claims the batch and uploads a finished-product photo.
6. The original contributor sees the batch timeline, product feedback, ranking, and rewards.

![Login and guest entry](docs/screenshots/submission-flow.png)

## Implemented features

- Student, reuse-group, and administrator demo roles, plus guest access.
- Point lookup and QR-code scanning flow with GPS distance validation.
- Photo upload, AI prediction, confidence feedback, and mock fallback.
- Two-step food-waste submission flow for “photograph first, confirm at the point later”.
- Batch aggregation, exclusive claiming, reuse-product upload, and contributor notifications.
- User history, traceability timeline, gallery, ranking, activity sign-up, and reward shop.
- Anti-abuse checks: point distance, 30-second cooldown, daily submission cap, perceptual-hash similarity checks, item counts, and optional EXIF age checks.
- SQLite initialization and seed data for a clean local demo.

## Technology

- Backend: Python, FastAPI, SQLAlchemy, SQLite
- Frontend: single-page HTML/CSS/JavaScript application
- AI: torchvision MobileNetV3 Small with ImageNet weights when available, category mapping and image-statistics heuristics, and a mock mode for lightweight demos
- Testing: FastAPI `TestClient` and an isolated temporary SQLite database

## Run locally

### Requirements

- Python 3.10 or newer
- `pip`
- Optional: a machine capable of installing PyTorch/torchvision; mock mode is available when a lightweight run is preferred

```bash
git clone https://github.com/zsy0222/LC_project.git
cd LC_project
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env  # Windows PowerShell: Copy-Item .env.example .env
```

For a lightweight local run, set `LC_AI_MOCK_MODE=true` in `.env`. The default configuration stores the SQLite database in `lc_project.db` and uploaded demo files in `uploads/`; both are ignored by Git.

```bash
python run.py
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) for the SPA or [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) for the generated API reference.

![Traceability view](docs/screenshots/traceability.png)

The seeded identities are demonstration records and do not represent real users. An administrator password is never stored in source code; set `LC_ADMIN_PASSWORD` locally only if an authenticated admin demo is required.

![Results and tracking](docs/screenshots/results-and-tracking.png)

## Repository structure

```text
.
├── README.md
├── LICENSE
├── requirements.txt
├── .env.example
├── run.py
├── test_all.py
├── docs/
│   ├── API.md
│   ├── DATABASE.md
│   ├── DESIGN_DECISIONS.md
│   ├── TESTING.md
│   └── screenshots/
├── image/                 # UI assets used by the SPA
├── src/
│   ├── api/               # FastAPI route groups
│   ├── services/          # AI, batch, carbon and notification logic
│   ├── web/               # SPA entry pages
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   └── main.py
└── tools/
    ├── assets/            # optional asset preparation scripts
    └── training/          # optional dataset/model training scripts
```

Local-only course material, presentation files, training inputs, model files, databases, uploads, and working notes are excluded from the public package through `.gitignore` and kept under `.local/` where applicable.

## Documentation

- [API overview](docs/API.md)
- [Database design](docs/DATABASE.md)
- [Key design decisions](docs/DESIGN_DECISIONS.md)
- [Testing and verification](docs/TESTING.md)

## My contribution

I designed and implemented the end-to-end demo: the user flow, FastAPI/SQLAlchemy data model, batch and reuse lifecycle, browser-facing SPA, AI fallback strategy, anti-abuse rules, seed data, tests, and release documentation. The project is intentionally scoped as a local portfolio demo rather than a production waste-management service.

## Limitations and status

- AI classification uses general ImageNet pretraining, mapping and heuristics; it is not a validated waste classifier and no accuracy percentage is claimed.
- GPS checks depend on browser permission and device accuracy. Demo mode can bypass them for a presentation.
- The authentication model is a local demo mechanism, not production identity management; there is no real campus account integration.
- SQLite, local uploads, wildcard CORS, seeded identities, and local static assets are suitable for demonstration only.
- Carbon factors are illustrative coefficients used by the demo flow, not a verified carbon-accounting result. The UI must not be read as a measured environmental impact report.
- No hosted deployment or public demo URL is claimed at this time. The current status is “local portfolio demo; active development”.

## Next steps

- Replace demo authentication and SQLite with deployment-ready services.
- Add a licensed, documented waste-image dataset and evaluate the classifier on a held-out set.
- Add stronger authorization, audit logging, and production file storage.
- Add browser end-to-end tests and publish a verified hosted demo or recording.

## License

Released under the [MIT License](LICENSE). See the asset note in `image/` before reusing individual images outside this project.
