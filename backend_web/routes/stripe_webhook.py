"""
Webhook Stripe para atualizar status de assinatura da organização.
"""
import json
from fastapi import APIRouter, Request, HTTPException, Header
from ..config import STRIPE_WEBHOOK_SECRET, STRIPE_SECRET_KEY
from ..database import SessionLocal
from ..models import Organization

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(None, alias="Stripe-Signature"),
):
    if not STRIPE_SECRET_KEY or not STRIPE_WEBHOOK_SECRET:
        raise HTTPException(status_code=501, detail="Stripe não configurado")
    payload = await request.body()
    try:
        import stripe
        stripe.api_key = STRIPE_SECRET_KEY
        event = stripe.Webhook.construct_event(
            payload, stripe_signature, STRIPE_WEBHOOK_SECRET
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail="Payload inválido")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Assinatura inválida: {e}")

    db = SessionLocal()
    try:
        if event["type"] == "customer.subscription.updated":
            sub = event["data"]["object"]
            customer_id = sub.get("customer")
            status = sub.get("status")
            org = db.query(Organization).filter(Organization.stripe_customer_id == customer_id).first()
            if org:
                org.stripe_subscription_status = status
                db.commit()
        elif event["type"] == "customer.subscription.deleted":
            sub = event["data"]["object"]
            customer_id = sub.get("customer")
            org = db.query(Organization).filter(Organization.stripe_customer_id == customer_id).first()
            if org:
                org.stripe_subscription_status = "canceled"
                db.commit()
    finally:
        db.close()

    return {"received": True}
