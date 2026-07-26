# Monti monti_string + Stripe integration

This branch implements a native monti_string generator and a minimal Stripe Checkout route.

Files added under Server/monti:
- monti_string.py         -> monti signature generation & montiai verification via gateway
- stripe_routes.py        -> FastAPI router that creates a Checkout Session and attaches monti signature

Also added:
- Server/.env.example     -> env template (DO NOT COMMIT real secrets)
- Server/requirements.txt -> python dependencies

Important notes:
- The implementation assumes the gateway proxy contract is POST /proxy with JSON:
  { "target": "https://api.montiai.com/<path>", "method": "POST", "headers": {...}, "body": {...} }
  If the gateway uses a different contract, update Server/monti/monti_string.py:verify_with_montiai accordingly.

- Set these GitHub Secrets (names):
  STRIPE_SECRET_KEY, STRIPE_PUBLISHABLE_KEY, STRIPE_WEBHOOK_SECRET,
  MONTI_SIGNING_KEY, MONTIAI_API_KEY, MONTIAI_NEURAL_AUTH, GATEWAY_URL (optional)

- The webhook template you provided has been noted. The repo is private; do not commit any secret values.

Next steps:
1) Confirm gateway proxy contract (or provide an example request/response) so verification calls are exact.
2) I can add an application entrypoint (e.g., Server/app.py) to mount the router and run FastAPI/uvicorn, if you want the code runnable in this repo.
3) Configure CI to inject env secrets and run tests.
