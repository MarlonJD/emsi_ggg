package config

import "testing"

func TestLoadDefaults(t *testing.T) {
	t.Setenv("APP_ENV", "")
	t.Setenv("HTTP_ADDR", "")
	t.Setenv("DATABASE_URL", "")
	t.Setenv("TELEMETRY_INGEST_KEY", "")

	cfg := Load()
	if cfg.AppEnv != "development" {
		t.Fatalf("AppEnv = %q, want development", cfg.AppEnv)
	}
	if cfg.HTTPAddr != ":8080" {
		t.Fatalf("HTTPAddr = %q, want :8080", cfg.HTTPAddr)
	}
	if cfg.DatabaseURL != "" {
		t.Fatalf("DatabaseURL = %q, want empty", cfg.DatabaseURL)
	}
}

func TestLoadEnvOverrides(t *testing.T) {
	t.Setenv("APP_ENV", "production")
	t.Setenv("HTTP_ADDR", ":9090")
	t.Setenv("DATABASE_URL", "postgres://example")
	t.Setenv("TELEMETRY_INGEST_KEY", "secret")

	cfg := Load()
	if cfg.AppEnv != "production" || cfg.HTTPAddr != ":9090" || cfg.DatabaseURL != "postgres://example" || cfg.TelemetryIngestKey != "secret" {
		t.Fatalf("unexpected config: %+v", cfg)
	}
}
