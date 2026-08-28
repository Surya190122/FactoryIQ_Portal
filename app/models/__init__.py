"""Import every model module so SQLAlchemy's Base.metadata is fully populated
before create_all() runs."""
from app.models import core, quality, supply_chain, after_sales, collaboration  # noqa: F401
