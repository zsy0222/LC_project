# Testing and verification

## Automated checks

Run the full API and logic test script from the project root:

```bash
python test_all.py
```

The script sets temporary database and upload paths before importing the application. It checks seed integrity, endpoint availability, submission and batch transitions, traceability, gallery/reward responses, GPS rejection, administrator bypass behavior, and the food-waste duplicate-image exception.

## Manual smoke test

1. Start the app with `python run.py`.
2. Open `/` and enter through a guest identity.
3. Select a category and collection point.
4. Use the demo/location confirmation, upload a test image, and confirm the submission.
5. Switch to the reuse view, claim a pending batch, and upload a finished-product image.
6. Open the user tracking view and confirm that the batch timeline and product feedback appear.
7. Open `/docs` and confirm that the API schema loads.

## Release checks

- Run `python test_all.py` in a clean virtual environment.
- Confirm that `.env` is absent from the commit and `.env.example` contains no real values.
- Confirm that `lc_project.db`, `uploads/`, `dataset/`, and `model/` are ignored.
- Refresh the screenshots in `docs/screenshots/` whenever the visible workflow changes.
- Verify image/icon provenance before redistributing the `image/` directory.
