"""Server-side monti_string implementation for MontiDroid.

This module generates a monti neural signature, signs the payload with HMAC-SHA256,
includes the sovereign neural anchor, and routes a verification request through the
configured gateway (pem.monti.bio by default) to the montiai verification endpoint.

Environment variables (set as GitHub Secrets / runtime env):
- MONTI_SIGNING_KEY: secret used for HMAC signing
- MONTIAI_API_KEY: API key for montiai (sent to montiai via gateway)
- MONTIAI_NEURAL_AUTH: sovereign wallet anchor (0xNEURAL...)
- GATEWAY_URL: https://pem.monti.bio (default)
- MONTIAI_PATH: path segment for the montiai API (without leading slash)

Note: This file contains no secrets. Do not commit .env with actual values.
"""

import os
import time
import hmac
import hashlib
import secrets
from typing import Dict, Any
import httpx

GATEWAY_URL = os.getenv("GATEWAY_URL", "https://pem.monti.bio")
MONTI_SIGNING_KEY = os.getenv("MONTI_SIGNING_KEY", "")
MONTIAI_API_KEY = os.getenv("MONTIAI_API_KEY", "")
MONTIAI_PATH = os.getenv("MONTIAI_PATH", "verify")
MONTIAI_NEURAL_AUTH = os.getenv("MONTIAI_NEURAL_AUTH", "")

PREFIX = "MONTI^JOHN^CHARLES^MONTI"


def _hmac_hex(secret: str, message: str) -> str:
    return hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()


async def verify_with_montiai(payload: Dict[str, Any], signature: str) -> Dict[str, Any]:
    """Send a verification request to the montiai API via the gateway proxy.

    Gateway proxy contract assumed:
      POST {GATEWAY_URL.rstrip('/')}/proxy
      JSON body: {"target": "https://api.montiai.com/{MONTIAI_PATH}", "method":"POST", "headers": {...}, "body": {...}}

    If your gateway uses a different contract, update this function accordingly.
    """
    target = f"https://api.montiai.com/{MONTIAI_PATH}"
    proxy_url = f"{GATEWAY_URL.rstrip('/')}/proxy"
    headers = {
        "Authorization": f"Bearer {MONTIAI_API_KEY}",
        "Content-Type": "application/json",
        "X-MONTI-SIGNATURE": signature,
    }
    body = {"payload": payload, "signature": signature}

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(proxy_url, json={"target": target, "method": "POST", "headers": headers, "body": body})
        resp.raise_for_status()
        return resp.json()


async def monti_string(order_id: str, actor: str = "user", extra: Dict[str, Any] = None) -> Dict[str, Any]:
    """Generate the montiai neural signature and optionally verify it with montiai.

    Returns a dict with keys:
      - montiai_neural_signature: the string prefix|hmac
      - payload: the payload signed
      - verification: montiai response (or failure marker)
    """
    ts = int(time.time())
    nonce = secrets.token_hex(8)
    payload = {
        "order_id": order_id,
        "actor": actor,
        "ts": ts,
        "nonce": nonce,
        "neural_auth": MONTIAI_NEURAL_AUTH,
        "extra": extra or {},
    }
    message = f"{order_id}|{actor}|{ts}|{nonce}|{MONTIAI_NEURAL_AUTH}"
    sig = _hmac_hex(MONTI_SIGNING_KEY, message)
    monti_signature = f"{PREFIX}|{sig}"

    try:
        verification = await verify_with_montiai(payload, monti_signature)
    except Exception as exc:
        # Do not raise here — return verification failure so callers can decide
        verification = {"status": "verification_failed", "error": str(exc)}

    return {"montiai_neural_signature": monti_signature, "payload": payload, "verification": verification}
