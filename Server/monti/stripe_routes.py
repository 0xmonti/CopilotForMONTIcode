from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import os
import stripe

from Server.monti.monti_string import monti_string

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")

router = APIRouter()

class CreateCheckoutRequest(BaseModel):
    amount: int  # in cents
    currency: str = "usd"
    order_id: str
    success_url: str
    cancel_url: str

@router.post("/create-checkout-session")
async def create_checkout(req: CreateCheckoutRequest):
    # 1) Generate monti signature
    monti = await monti_string(order_id=req.order_id, actor="checkout")
    signature = monti["montiai_neural_signature"]

    # 2) Create Stripe Checkout Session and attach montiai signature as metadata
    try:
        session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            line_items=[{"price_data": {
                "currency": req.currency,
                "product_data": {"name": f"Order {req.order_id}"},
                "unit_amount": req.amount
            }, "quantity": 1}],
            mode="payment",
            success_url=req.success_url,
            cancel_url=req.cancel_url,
            metadata={"montiai_neural_signature": signature, "order_id": req.order_id},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {"sessionId": session.id, "sessionUrl": getattr(session, 'url', None), "montiai_neural_signature": signature}
