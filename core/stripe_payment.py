"""Optional Stripe helpers.

Stripe is not wired into the active checkout flow. Paystack is the default
payment provider. Keep this module for future Stripe enablement only.
"""

import stripe

from core import settings

stripe.api_key = settings.STRIPE_SECRET_KEY


async def create_checkout_session(quantity: int, success_url: str, cancel_url: str):
    if not settings.STRIPE_SECRET_KEY:
        raise ValueError("STRIPE_SECRET_KEY is not configured")

    session = stripe.checkout.Session.create(
        payment_method_types=["card"],
        line_items=[
            {
                "price_data": {
                    "currency": "ngn",
                    "product_data": {"name": "Order payment"},
                    "unit_amount": quantity * 100,
                },
                "quantity": 1,
            }
        ],
        mode="payment",
        success_url=success_url,
        cancel_url=cancel_url,
    )
    return {"id": session.id, "url": session.url}
