"""populate tables

Revision ID: 32c685087073
Revises: a989996a6351
Create Date: 2025-08-07 18:44:57.279882

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "32c685087073"
down_revision: Union[str, Sequence[str], None] = "a989996a6351"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    # Добавляем тестовые данные для зданий
    buildings = sa.table(
        "buildings",
        sa.column("address", sa.String),
        sa.column("latitude", sa.Float),
        sa.column("longitude", sa.Float),
    )

    op.bulk_insert(
        buildings,
        [
            {
                "address": "г. Москва, ул. Ленина 1, офис 3",
                "latitude": 55.7558,
                "longitude": 37.6173,
            },
            {
                "address": "г. Санкт-Петербург, Невский проспект 20",
                "latitude": 59.9343,
                "longitude": 30.3351,
            },
            {
                "address": "г. Новосибирск, Красный проспект 30",
                "latitude": 55.0415,
                "longitude": 82.9346,
            },
        ],
    )

    # Добавляем тестовые данные для деятельности
    activities = sa.table(
        "activities",
        sa.column("id", sa.Integer),
        sa.column("name", sa.String),
        sa.column("parent_id", sa.Integer),
        sa.column("level", sa.Integer),
    )

    op.bulk_insert(
        activities,
        [
            {"id": 1, "name": "Еда", "level": 0},
            {"id": 2, "name": "Мясная продукция", "parent_id": 1, "level": 1},
            {"id": 3, "name": "Молочная продукция", "parent_id": 1, "level": 1},
            {"id": 4, "name": "Автомобили", "level": 0},
            {"id": 5, "name": "Грузовые", "parent_id": 4, "level": 1},
            {"id": 6, "name": "Легковые", "parent_id": 4, "level": 1},
            {"id": 7, "name": "Запчасти", "parent_id": 6, "level": 2},
            {"id": 8, "name": "Аксессуары", "parent_id": 6, "level": 2},
        ],
        multiinsert=False,
    )

    # Добавляем тестовые данные для организаций
    organizations = sa.table(
        "organizations",
        sa.column("id", sa.Integer),
        sa.column("name", sa.String),
        sa.column("building_id", sa.Integer),
    )

    op.bulk_insert(
        organizations,
        [
            {"id": 1, "name": 'ООО "Рога и Копыта"', "building_id": 1},
            {"id": 2, "name": "ИП Молочный Двор", "building_id": 1},
            {"id": 3, "name": 'Автосервис "Быстрый старт"', "building_id": 2},
            {"id": 4, "name": 'Мясная лавка "Сочный стейк"', "building_id": 3},
        ],
    )

    # Добавляем связи организаций и деятельности
    org_activities = sa.table(
        "organization_activities",
        sa.column("organization_id", sa.Integer),
        sa.column("activity_id", sa.Integer),
    )

    op.bulk_insert(
        org_activities,
        [
            {"organization_id": 1, "activity_id": 2},
            {"organization_id": 2, "activity_id": 3},
            {"organization_id": 3, "activity_id": 5},
            {"organization_id": 3, "activity_id": 7},
            {"organization_id": 4, "activity_id": 2},
        ],
    )

    # Добавляем телефоны организаций
    phones = sa.table(
        "phone_numbers",
        sa.column("organization_id", sa.Integer),
        sa.column("phone", sa.String),
    )

    op.bulk_insert(
        phones,
        [
            {"organization_id": 1, "phone": "8-923-666-13-13"},
            {"organization_id": 1, "phone": "2-222-222"},
            {"organization_id": 2, "phone": "3-333-333"},
            {"organization_id": 3, "phone": "4-444-444"},
            {"organization_id": 4, "phone": "5-555-555"},
        ],
    )


def downgrade():
    op.drop_table("phone_numbers")
    op.drop_table("organization_activities")
    op.drop_table("organizations")
    op.drop_table("activities")
    op.drop_table("buildings")
