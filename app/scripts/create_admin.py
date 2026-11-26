"""Создаёт (или повышает до admin) пользователя из ADMIN_EMAIL / ADMIN_PASSWORD. Идемпотентен."""
from app import models  # noqa: F401  (регистрирует все модели для мапперов SQLAlchemy)
from app.core.config import settings
from app.core.database import SessionLocal
from app.modules.users import service
from app.modules.users.models import UserRole
from app.modules.users.schemas import UserCreate


def main() -> None:
    if not settings.admin_email or not settings.admin_password:
        print("ADMIN_EMAIL/ADMIN_PASSWORD не заданы — пропускаю создание администратора")
        return
    with SessionLocal() as db:
        user = service.get_by_email(db, settings.admin_email)
        if user is None:
            data = UserCreate(
                email=settings.admin_email, full_name=settings.admin_full_name, password=settings.admin_password
            )
            service.create_user(db, data, role=UserRole.ADMIN)
            print(f"Администратор {settings.admin_email} создан")
        elif user.role != UserRole.ADMIN:
            user.role = UserRole.ADMIN
            db.commit()
            print(f"Пользователь {settings.admin_email} повышен до admin")
        else:
            print("Администратор уже существует")


if __name__ == "__main__":
    main()
