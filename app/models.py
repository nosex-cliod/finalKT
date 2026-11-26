"""Импорт всех моделей: нужен Alembic и тестам, чтобы Base.metadata знала обо всех таблицах."""
from app.modules.comments.models import Comment  # noqa: F401
from app.modules.notifications.models import Notification  # noqa: F401
from app.modules.tickets.models import Ticket  # noqa: F401
from app.modules.users.models import User  # noqa: F401
