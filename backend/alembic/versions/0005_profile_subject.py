"""bind profiles to immutable Supabase subjects

Revision ID: 0005_profile_subject
Revises: 0004_kwris_groundwater_well_catalogue
"""
from alembic import op
import sqlalchemy as sa
revision = "0005_profile_subject"
down_revision = "0004_kwris_groundwater_well_catalogue"
branch_labels = None
depends_on = None

def upgrade():
    inspector = sa.inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("user_profiles")}
    if "auth_subject" not in columns:
        op.add_column("user_profiles", sa.Column("auth_subject", sa.String(length=64), nullable=True))
    indexes = {index["name"] for index in inspector.get_indexes("user_profiles")}
    if "ix_user_profiles_auth_subject" not in indexes:
        op.create_index("ix_user_profiles_auth_subject", "user_profiles", ["auth_subject"], unique=True)

def downgrade():
    op.drop_index("ix_user_profiles_auth_subject", table_name="user_profiles")
    op.drop_column("user_profiles", "auth_subject")
