"""Local inventory schema. Product metadata belongs to the supplier."""
from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Branch(Base):
    __tablename__ = "branches"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint(
        "(role = 'admin' AND username = 'admin' AND branch_id IS NULL) OR "
        "(role = 'common' AND username <> 'admin' AND branch_id IS NOT NULL)",
        name="valid_account"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(12))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    branch_id: Mapped[int | None] = mapped_column(ForeignKey("branches.id"))
    branch: Mapped[Branch | None] = relationship()


class Stock(Base):
    __tablename__ = "stock"
    __table_args__ = (CheckConstraint("quantity >= 0", name="nonnegative_stock"),)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), primary_key=True)
    product_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    quantity: Mapped[int] = mapped_column(Integer)
    branch: Mapped[Branch] = relationship()
