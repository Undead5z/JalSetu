"""add separate KWRIS hydrometeorological station catalogue

Revision ID: 0003_kwris_station_catalogue
Revises: 0002_groundwater_telemetry_staging
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_kwris_station_catalogue"
down_revision = "0002_groundwater_telemetry_staging"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if "hydrometeorological_stations" in sa.inspect(op.get_bind()).get_table_names():
        return
    op.create_table("hydrometeorological_stations", sa.Column("id", sa.Integer, primary_key=True), sa.Column("created_at", sa.DateTime(timezone=True)), sa.Column("updated_at", sa.DateTime(timezone=True)), sa.Column("station_code", sa.String(100), nullable=False, unique=True), sa.Column("location_code", sa.String(100), nullable=False), sa.Column("location_name", sa.String(200), nullable=False), sa.Column("station_type_code", sa.String(50), nullable=False), sa.Column("latitude", sa.Float, nullable=False), sa.Column("longitude", sa.Float, nullable=False), sa.Column("taluk", sa.String(100)), sa.Column("basin", sa.String(200)), sa.Column("sub_basin", sa.String(200)), sa.Column("reported_data_availability", sa.String(100)), sa.Column("region_id", sa.Integer, sa.ForeignKey("regions.id"), nullable=False), sa.Column("source_id", sa.Integer, sa.ForeignKey("dataset_sources.id"), nullable=False), sa.Column("metadata", sa.JSON))
    op.create_index("ix_hydrometeorological_stations_region_id", "hydrometeorological_stations", ["region_id"])
    op.create_index("ix_hydrometeorological_stations_source_id", "hydrometeorological_stations", ["source_id"])


def downgrade() -> None:
    if "hydrometeorological_stations" in sa.inspect(op.get_bind()).get_table_names():
        op.drop_table("hydrometeorological_stations")
