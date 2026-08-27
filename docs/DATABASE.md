# Database design

The demo uses SQLite through SQLAlchemy. `src/database.py` creates the schema on startup and performs small additive migrations for fields introduced during development. A fresh run needs no manual database setup.

## Tables

| Table | Responsibility |
|---|---|
| `users` | Student, reuse-group, and administrator demo identities |
| `points` | QR-coded collection locations and GPS geometry |
| `batches` | Date/point/category aggregation and lifecycle status |
| `submissions` | Uploaded contribution, AI result, quantity, hash, and score |
| `reuse_items` | Finished-product feedback attached to a batch |
| `notifications` | Contributor-facing lifecycle notifications |
| `carbon_factors` | Demo route coefficients by waste category |
| `shop_orders` | Reward-shop purchase records |
| `activities` | Campus recycling activities |
| `activity_joins` | Activity participation records |

## Lifecycle

```text
submission → batch(pending) → batch(claimed) → reuse item → batch(done)
```

The batch identifier is the shared join point between the original submission, the reuse-side claim, the finished product, and the contributor's tracking view. A user's score is calculated from the configured demo coefficient, item count, and streak multiplier.

## Local data policy

`lc_project.db` and `uploads/` are runtime outputs and are ignored by Git. They should not be copied into a public repository because they may contain generated records or user-uploaded images.
