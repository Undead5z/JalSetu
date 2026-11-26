"""add KWRIS groundwater well directory metadata

Revision ID: 0004_kwris_groundwater_well_catalogue
Revises: 0003_kwris_station_catalogue
"""
from alembic import op
import sqlalchemy as sa
revision = "0004_kwris_groundwater_well_catalogue"
down_revision = "0003_kwris_station_catalogue"
branch_labels = None
depends_on = None

def upgrade() -> None:
    if "groundwater_well_catalogue" in sa.inspect(op.get_bind()).get_table_names(): return
    op.create_table("groundwater_well_catalogue", sa.Column("id", sa.Integer, primary_key=True), sa.Column("created_at", sa.DateTime(timezone=True)), sa.Column("updated_at", sa.DateTime(timezone=True)), sa.Column("well_number", sa.String(100), nullable=False, unique=True), sa.Column("location_name", sa.String(200), nullable=False), sa.Column("well_type", sa.String(100), nullable=False), sa.Column("latitude", sa.Float, nullable=False), sa.Column("longitude", sa.Float, nullable=False), sa.Column("taluk", sa.String(100)), sa.Column("gram_panchayat", sa.String(200)), sa.Column("basin", sa.String(200)), sa.Column("sub_basin", sa.String(200)), sa.Column("logger_id", sa.String(100)), sa.Column("manual_data_availability", sa.String(100)), sa.Column("dwlr_data_availability", sa.String(100)), sa.Column("region_id", sa.Integer, sa.ForeignKey("regions.id"), nullable=False), sa.Column("source_id", sa.Integer, sa.ForeignKey("dataset_sources.id"), nullable=False), sa.Column("metadata", sa.JSON))
    op.create_index("ix_groundwater_well_catalogue_region_id", "groundwater_well_catalogue", ["region_id"])
    op.create_index("ix_groundwater_well_catalogue_source_id", "groundwater_well_catalogue", ["source_id"])

def downgrade() -> None:
    if "groundwater_well_catalogue" in sa.inspect(op.get_bind()).get_table_names(): op.drop_table("groundwater_well_catalogue")
