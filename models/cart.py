from __future__ import annotations

from core.db import Base
from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    TIMESTAMP,
    UniqueConstraint,
    Index,
    text,
)
from sqlalchemy.orm import relationship

from models.product import Product


class Cart(Base):
    __tablename__ = "cart"
    __table_args__ = (
        UniqueConstraint("customer_id", "product_id", name="uq_cart_customer_product"),
        Index("ix_cart_customer_id", "customer_id"),
        Index("ix_cart_product_id", "product_id"),
    )

    id = Column(Integer, primary_key=True, nullable=False)
    product_id = Column(
        ForeignKey(column="products.id", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
    )
    customer_id = Column(
        ForeignKey(column="customers.id", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
    )
    quantity = Column(Integer, nullable=False, default=1)
    created_timestamp = Column(TIMESTAMP(timezone=True), server_default=text("now()"))
    updated_timestamp = Column(DateTime, nullable=True)

    customer = relationship("Customer", back_populates="cart_items")
    product = relationship(Product, back_populates="cart_items")
