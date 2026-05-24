package migrations

import (
	"context"
	"database/sql"
	"fmt"
	"io/fs"
	"slices"
	"strings"
)

type Result struct {
	Applied []string
	Skipped []string
}

func Apply(ctx context.Context, db *sql.DB, files fs.FS) (Result, error) {
	if db == nil {
		return Result{}, fmt.Errorf("db is nil")
	}
	if err := ensureBookkeeping(ctx, db); err != nil {
		return Result{}, err
	}

	entries, err := fs.ReadDir(files, ".")
	if err != nil {
		return Result{}, err
	}
	names := make([]string, 0, len(entries))
	for _, entry := range entries {
		if entry.IsDir() || !strings.HasSuffix(entry.Name(), ".sql") {
			continue
		}
		names = append(names, entry.Name())
	}
	slices.Sort(names)

	var result Result
	for _, name := range names {
		applied, err := isApplied(ctx, db, name)
		if err != nil {
			return result, err
		}
		if applied {
			result.Skipped = append(result.Skipped, name)
			continue
		}

		sqlBytes, err := fs.ReadFile(files, name)
		if err != nil {
			return result, err
		}
		if err := applyOne(ctx, db, name, string(sqlBytes)); err != nil {
			return result, err
		}
		result.Applied = append(result.Applied, name)
	}

	return result, nil
}

func ensureBookkeeping(ctx context.Context, db *sql.DB) error {
	_, err := db.ExecContext(ctx, `
		CREATE SCHEMA IF NOT EXISTS app;
		CREATE TABLE IF NOT EXISTS app.schema_migrations (
			version TEXT PRIMARY KEY,
			applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
		);
	`)
	return err
}

func isApplied(ctx context.Context, db *sql.DB, version string) (bool, error) {
	var exists bool
	err := db.QueryRowContext(ctx, `SELECT EXISTS (SELECT 1 FROM app.schema_migrations WHERE version = $1)`, version).Scan(&exists)
	return exists, err
}

func applyOne(ctx context.Context, db *sql.DB, version, script string) error {
	tx, err := db.BeginTx(ctx, nil)
	if err != nil {
		return err
	}
	defer func() {
		if err != nil {
			_ = tx.Rollback()
		}
	}()

	if _, err = tx.ExecContext(ctx, script); err != nil {
		return fmt.Errorf("apply %s: %w", version, err)
	}
	if _, err = tx.ExecContext(ctx, `INSERT INTO app.schema_migrations(version) VALUES ($1)`, version); err != nil {
		return fmt.Errorf("record %s: %w", version, err)
	}
	if err = tx.Commit(); err != nil {
		return err
	}
	return nil
}
