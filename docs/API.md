# API overview

The FastAPI service mounts all application routes under `/api`. The complete, interactive request/response schema is available at `/docs` after starting the app.

## Public and demo data

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/users` | List seeded demo identities |
| GET | `/points` | List collection points |
| GET | `/scan?qr_code=...` | Resolve a point QR code |
| GET | `/config/demo` | Read demo/GPS configuration exposed to the UI |
| GET | `/rank` | Return the carbon-score ranking |
| GET | `/activities` | List campus activities |
| GET | `/knowledge/treatments` | List treatment knowledge entries |
| GET | `/knowledge/treatment/{key}` | Read one treatment entry |
| GET | `/gallery` | List featured reuse products |
| GET | `/shop` | List reward-shop items |

## Authentication

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/auth/guests` | List guest/demo identities |
| POST | `/auth/register` | Register a local demo user |
| GET | `/auth/login` | Log in to a local demo account |

This is intentionally not production authentication. Passwords are local-only and the seeded administrator credential is supplied through `LC_ADMIN_PASSWORD`, never committed to the repository.

## AI and uploads

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/ai/status` | Report the available AI mode |
| POST | `/upload` | Store a submitted image |
| POST | `/predict` | Predict waste category and condition from an image |
| POST | `/photo/hash` | Calculate a perceptual image hash |

## Submissions and batches

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/submission/pending` | Save the first step of a two-step submission |
| GET | `/submission/pending/{user_id}` | List a user's pending submissions |
| POST | `/submission/{id}/confirm` | Confirm a pending submission at a point |
| POST | `/submission` | Submit and confirm in one request |
| GET | `/submission/cooldown` | Read the current point cooldown |
| GET | `/user/{id}/submissions` | List a user's submissions |
| GET | `/batches` | List batches, optionally filtered by status |
| POST | `/batch/claim` | Claim an available batch for reuse |
| POST | `/batch/reuse` | Upload a finished-product record |
| GET | `/batch/{batch_id}/story` | Read the traceability timeline |

## User, rewards and activities

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/user/{id}/profile` | Read profile and score data |
| GET | `/user/{id}/streak` | Read submission streak data |
| GET | `/user/{id}/tracking` | Read traceability items |
| GET | `/user/{id}/reward-status` | Read tree/badge progress |
| POST | `/user/{id}/claim-reward` | Claim an unlocked reward |
| GET | `/gallery/mine` | List a user's products |
| POST | `/gallery/feature` | Feature a product in the gallery |
| GET | `/shop/orders` | List reward orders |
| POST | `/shop/buy` | Buy a reward-shop item |
| POST | `/shop/orders/{id}/receive` | Mark an order as received |
| POST | `/activities/{id}/join` | Join an activity |
| POST | `/activities/{id}/upload` | Upload an activity result |
| DELETE | `/activities/{id}/leave` | Leave an activity |
| POST | `/activities/create` | Create a demo activity |
| POST | `/user/{id}/notifications/read_all` | Mark notifications as read |
