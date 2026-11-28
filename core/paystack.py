import logging

from httpx import AsyncClient

from core import settings
from core.errors import InvalidRequest
from models import Customer, Order

logger = logging.getLogger(__name__)


class PaystackClient:
    def __init__(self, client=AsyncClient):
        self.client: AsyncClient = client(
            base_url=settings.paystack_config.BASE_URL,
            headers={"Authorization": f"Bearer {settings.paystack_config.SECRET_KEY}"},
        )

    async def initialize_payment(self, email, amount, channel, **kwargs):
        customer: Customer = kwargs.get("customer")
        order: Order = kwargs.get("order")
        metadata = {
            "customer_id": customer.id,
            "customer_first_name": customer.first_name,
            "customer_last_name": customer.last_name,
            "order_id": order.id,
            "custom_fields": [
                {
                    "display_name": "Order ID",
                    "display_id": "Order ID",
                    "value": order.total_amount,
                }
            ],
        }
        try:
            rsp = await self.client.post(
                "transaction/initialize",
                json={
                    "email": email,
                    "amount": amount * 100,
                    "channel": channel,
                    "callback_url": settings.paystack_config.CALLBACK_URL,
                    "metadata": metadata,
                },
            )
            rsp.raise_for_status()
            return rsp.json()
        except Exception as e:
            logger.error("Paystack initialize_payment failed: %s", e)
            raise InvalidRequest("Unable to initialize payment with Paystack") from e

    async def verify_payment(self, payment_ref):
        try:
            rsp = await self.client.get(url=f"transaction/verify/{payment_ref}")
            rsp.raise_for_status()
            return rsp.json()["data"]
        except Exception as e:
            logger.error("Paystack verify_payment failed: %s", e)
            raise InvalidRequest("Unable to verify payment with Paystack") from e


def get_paystack():
    return PaystackClient()
