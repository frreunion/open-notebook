from open_notebook.database.async_migrate import AsyncMigrationManager


def test_migration_30_registered_and_balanced():
    manager = AsyncMigrationManager()
    assert len(manager.up_migrations) >= 30
    assert len(manager.up_migrations) == len(manager.down_migrations)

    up_sql = manager.up_migrations[29].sql
    down_sql = manager.down_migrations[29].sql

    for table in (
        "paper_metadata",
        "experiment_group",
        "experiment_run",
        "literature_matrix",
        "matrix_cell",
        "reproduces",
        "derived_from",
    ):
        assert table in up_sql
        assert f"REMOVE TABLE IF EXISTS {table}" in down_sql

    # Dynamic JSON fields must use FLEXIBLE in SCHEMAFULL tables.
    assert "hyperparams ON TABLE experiment_run FLEXIBLE" in up_sql
    assert "metrics ON TABLE experiment_run FLEXIBLE" in up_sql
    assert "reported_metrics ON TABLE experiment_run FLEXIBLE" in up_sql
    assert "primary_metrics ON TABLE experiment_group FLEXIBLE" in up_sql
    assert "columns ON TABLE literature_matrix FLEXIBLE" in up_sql

    # Cascade delete events must exist.
    assert "paper_research_source_delete" in up_sql
    assert "experiment_group_delete" in up_sql
    assert "literature_matrix_delete" in up_sql
