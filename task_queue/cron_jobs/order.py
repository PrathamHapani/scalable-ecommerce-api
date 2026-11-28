from crud import CRUDOrder
from models import Order
from schemas.base import OrderStatusEnum


async def check_order_items_and_update_order_status_to_shipped(ctx):
    """Mark processing orders as shipped once every item is shipped."""
    crud_order: CRUDOrder = ctx["crud_order"]
    orders = await crud_order.get_all_orders()

    for order in orders:
        if order.status != OrderStatusEnum.PROCESSING:
            continue
        if not order.order_items:
            continue

        item_statuses = [item.status for item in order.order_items]
        if OrderStatusEnum.PROCESSING in item_statuses:
            continue
        if OrderStatusEnum.REFUNDED in item_statuses:
            continue
        if all(status == OrderStatusEnum.SHIPPED for status in item_statuses):
            await crud_order.update(
                id=order.id, data_obj={Order.STATUS: OrderStatusEnum.SHIPPED}
            )
