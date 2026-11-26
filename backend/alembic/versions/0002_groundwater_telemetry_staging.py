"""preserve six-hour groundwater telemetry without scientific interpretation

Revision ID: 0002_groundwater_telemetry_staging
Revises: 0001_initial_schema
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_groundwater_telemetry_staging"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    if "raw_groundwater_telemetry" not in tables:
        op.create_table(
            "raw_groundwater_telemetry",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column("created_at", sa.DateTime(timezone=True)),
            sa.Column("updated_at", sa.DateTime(timezone=True)),
            sa.Column("source_id", sa.Integer, sa.ForeignKey("dataset_sources.id"), nullable=False),
            sa.Column("import_job_id", sa.Integer, sa.ForeignKey("data_import_jobs.id")),
            sa.Column("station_id", sa.Integer, sa.ForeignKey("monitoring_stations.id")),
            sa.Column("source_station_identifier", sa.String(200)),
            sa.Column("source_district", sa.String(100)),
            sa.Column("original_timestamp", sa.String(100), nullable=False),
            sa.Column("timestamp_local", sa.DateTime),
            sa.Column("timestamp_timezone_status", sa.String(50), nullable=False),
            sa.Column("original_value", sa.Float, nullable=False),
            sa.Column("original_unit_label", sa.String(100), nullable=False),
            sa.Column("datum_status", sa.String(50), nullable=False),
            sa.Column("quality_status", sa.String(100), nullable=False),
            sa.Column("source_row_number", sa.Integer, nullable=False),
            sa.Column("record_hash", sa.String(64), nullable=False, unique=True),
        )
        for name in ("source_id", "import_job_id", "station_id", "source_station_identifier", "source_district", "record_hash"):
            op.create_index(f"ix_raw_groundwater_telemetry_{name}", "raw_groundwater_telemetry", [name])
    existing = {column["name"] for column in inspector.get_columns("groundwater_observations")}
    with op.batch_alter_table("groundwater_observations") as batch:
        if "observation_timestamp" not in existing:
            batch.add_column(sa.Column("observation_timestamp", sa.DateTime(timezone=True)))
        if "original_timestamp" not in existing:
            batch.add_column(sa.Column("original_timestamp", sa.String(100)))
        if "timestamp_timezone_status" not in existing:
            batch.add_column(sa.Column("timestamp_timezone_status", sa.String(50)))


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "raw_groundwater_telemetry" in inspector.get_table_names():
        op.drop_table("raw_groundwater_telemetry")
    existing = {column["name"] for column in inspector.get_columns("groundwater_observations")}
    with op.batch_alter_table("groundwater_observations") as batch:
        for column in ("timestamp_timezone_status", "original_timestamp", "observation_timestamp"):
            if column in existing:
                batch.drop_column(column)
