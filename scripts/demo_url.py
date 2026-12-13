from urllib.parse import urlencode

from sqlalchemy import select

from app.core.config import get_settings
from app.database import new_session
from app.models import Tenant, Widget

with new_session() as session:
    widget = session.scalar(
        select(Widget)
        .join(Tenant)
        .where(Tenant.slug == "demo-a", Widget.is_active.is_(True))
        .order_by(Widget.created_at)
        .limit(1)
    )
    if widget is None:
        raise SystemExit("Run python -m app.seed first; the demo widget must be active.")
    print(
        "http://localhost:5500/?"
        + urlencode(
            {
                "widget": str(widget.public_id),
                "api": get_settings().public_base_url,
            }
        )
    )
