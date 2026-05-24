package main

import (
	"context"
	"log/slog"
	"os"
	"time"

	"emsi_go_api/internal/config"
	"emsi_go_api/internal/database"
	"emsi_go_api/internal/migrations"
	migrationfiles "emsi_go_api/migrations"
)

func main() {
	logger := slog.New(slog.NewJSONHandler(os.Stdout, nil))
	cfg := config.Load()

	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Minute)
	defer cancel()

	db, err := database.Open(ctx, cfg.DatabaseURL)
	if err != nil {
		logger.Error("open database", "error", err)
		os.Exit(1)
	}
	defer db.Close()

	result, err := migrations.Apply(ctx, db, migrationfiles.Files)
	if err != nil {
		logger.Error("apply migrations", "error", err)
		os.Exit(1)
	}

	logger.Info("migrations complete", "applied", result.Applied, "skipped", result.Skipped)
}
