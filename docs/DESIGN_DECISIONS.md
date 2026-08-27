# Key design decisions

## A single SPA with role-oriented tabs

The front end uses native HTML/CSS/JavaScript and a single page instead of introducing a framework. This keeps the demo easy to run and makes the shared hand-off visible across the student, reuse, and ranking views.

## Batch first, individual item second

Submissions are grouped by point, date, waste category, and condition. A reuse group claims a batch rather than negotiating over individual submissions. This mirrors a realistic collection hand-off while preserving an item-level contributor history.

## Two-step confirmation for food waste

Food waste can be photographed before the contributor reaches the point. The second step performs the location check when the item is actually delivered. Other categories can use the one-step flow.

## Layered AI fallback

The service first attempts the available local model path, then uses the implemented mapping/heuristics, and finally supports an explicit mock mode. The UI remains demonstrable when PyTorch weights are unavailable, while the README avoids presenting the result as a validated classifier.

## Anti-abuse is part of the domain model

Location, cooldown, daily caps, image similarity, item counts, and optional EXIF checks are handled around submission creation. These checks protect the demo's traceability story without pretending to provide production-grade fraud detection.

## Configuration stays outside source control

Runtime paths, demo switches, and the optional administrator password are read from environment variables. `.env.example` documents the available settings and `.env` is ignored.
