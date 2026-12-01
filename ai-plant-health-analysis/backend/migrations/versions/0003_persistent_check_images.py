"""Store plant check images in durable database storage.

Revision ID: 0003_persistent_check_images
Revises: 0002_optional_check_image
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision = "0003_persistent_check_images"
down_revision = "0002_optional_check_image"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("plant_checks", sa.Column("image_data", mysql.LONGBLOB(), nullable=True))
    op.add_column("plant_checks", sa.Column("image_mime", sa.String(50), nullable=True))


def downgrade():
    op.drop_column("plant_checks", "image_mime")
    op.drop_column("plant_checks", "image_data")
