"""Create people, plants, and plant_checks.

Revision ID: 0001_initial
Revises:
"""

from alembic import op
import sqlalchemy as sa


revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "people",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("email_key", sa.String(254), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email_key", name="uq_people_email_key"),
    )
    op.create_table(
        "plants",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("person_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("type", sa.String(50), nullable=False),
        sa.Column("location", sa.String(150), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["person_id"], ["people.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_plants_person_id", "plants", ["person_id"])
    op.create_table(
        "plant_checks",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("plant_id", sa.Integer(), nullable=True),
        sa.Column("plant_name", sa.String(100), nullable=False),
        sa.Column("plant_type", sa.String(50), nullable=False),
        sa.Column("location", sa.String(150), nullable=True),
        sa.Column("symptom", sa.Text(), nullable=False),
        sa.Column("possible_issue", sa.String(500), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("care_suggestions", sa.JSON(), nullable=False),
        sa.Column("expert_advice", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["plant_id"], ["plants.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_plant_checks_plant_id", "plant_checks", ["plant_id"])
    op.create_index("ix_plant_checks_created_at", "plant_checks", ["created_at"])


def downgrade():
    op.drop_index("ix_plant_checks_created_at", table_name="plant_checks")
    op.drop_index("ix_plant_checks_plant_id", table_name="plant_checks")
    op.drop_table("plant_checks")
    op.drop_index("ix_plants_person_id", table_name="plants")
    op.drop_table("plants")
    op.drop_table("people")
