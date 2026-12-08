from alembic import op


revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist WITH SCHEMA public")
    op.execute("""
        ALTER TABLE reservations ADD CONSTRAINT ex_reservations_no_overlap
        EXCLUDE USING gist (
            room_id public.gist_int4_ops WITH =,
            tstzrange(start_at, end_at, '[)') WITH &&
        ) WHERE (status = 'active')
    """)
    op.create_index(
        "ix_reservations_user_future", "reservations", ["user_id", "start_at"],
        postgresql_where="status = 'active'",
    )


def downgrade() -> None:
    op.drop_index("ix_reservations_user_future", table_name="reservations")
    op.drop_constraint("ex_reservations_no_overlap", "reservations")
    # btree_gist é compartilhada pelo banco: não removê-la no downgrade.
