"""Store optional uploaded images for plant checks.

Revision ID: 0002_optional_check_image
Revises: 0001_initial
"""

from alembic import op
import sqlalchemy as sa


revision = "0002_optional_check_image"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("plant_checks", sa.Column("image_path", sa.String(255), nullable=True))


def downgrade():
    op.drop_column("plant_checks", "image_path")
