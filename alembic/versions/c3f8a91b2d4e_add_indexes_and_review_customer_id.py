"""add indexes and review customer_id

Revision ID: c3f8a91b2d4e
Revises: 24b2bbd40025
Create Date: 2026-03-28 10:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "c3f8a91b2d4e"
down_revision: Union[str, None] = "24b2bbd40025"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "product_reviews",
        sa.Column("customer_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_product_reviews_customer_id_customers",
        "product_reviews",
        "customers",
        ["customer_id"],
        ["id"],
        ondelete="CASCADE",
        onupdate="CASCADE",
    )
    op.create_index("ix_product_reviews_customer_id", "product_reviews", ["customer_id"])
    op.create_index("ix_product_reviews_product_id", "product_reviews", ["product_id"])

    op.create_unique_constraint(
        "uq_cart_customer_product", "cart", ["customer_id", "product_id"]
    )
    op.create_index("ix_cart_customer_id", "cart", ["customer_id"])
    op.create_index("ix_cart_product_id", "cart", ["product_id"])

    op.create_index("ix_orders_customer_id", "orders", ["customer_id"])
    op.create_index("ix_order_items_order_id", "order_items", ["order_id"])
    op.create_index("ix_order_items_vendor_id", "order_items", ["vendor_id"])
    op.create_index("ix_order_items_product_id", "order_items", ["product_id"])
    op.create_index("ix_payment_details_payment_ref", "payment_details", ["payment_ref"])
    op.create_index("ix_refresh_tokens_auth_id", "refresh_tokens", ["auth_id"])
    op.create_index("ix_otp_auth_id", "otp", ["auth_id"])
    op.create_index("ix_products_vendor_id", "products", ["vendor_id"])


def downgrade() -> None:
    op.drop_index("ix_products_vendor_id", table_name="products")
    op.drop_index("ix_otp_auth_id", table_name="otp")
    op.drop_index("ix_refresh_tokens_auth_id", table_name="refresh_tokens")
    op.drop_index("ix_payment_details_payment_ref", table_name="payment_details")
    op.drop_index("ix_order_items_product_id", table_name="order_items")
    op.drop_index("ix_order_items_vendor_id", table_name="order_items")
    op.drop_index("ix_order_items_order_id", table_name="order_items")
    op.drop_index("ix_orders_customer_id", table_name="orders")
    op.drop_index("ix_cart_product_id", table_name="cart")
    op.drop_index("ix_cart_customer_id", table_name="cart")
    op.drop_constraint("uq_cart_customer_product", "cart", type_="unique")
    op.drop_index("ix_product_reviews_product_id", table_name="product_reviews")
    op.drop_index("ix_product_reviews_customer_id", table_name="product_reviews")
    op.drop_constraint(
        "fk_product_reviews_customer_id_customers",
        "product_reviews",
        type_="foreignkey",
    )
    op.drop_column("product_reviews", "customer_id")
