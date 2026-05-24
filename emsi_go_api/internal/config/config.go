package config

import "os"

type Config struct {
	AppEnv             string
	HTTPAddr           string
	DatabaseURL        string
	TelemetryIngestKey string
}

func Load() Config {
	return Config{
		AppEnv:             getenv("APP_ENV", "development"),
		HTTPAddr:           getenv("HTTP_ADDR", ":8080"),
		DatabaseURL:        os.Getenv("DATABASE_URL"),
		TelemetryIngestKey: os.Getenv("TELEMETRY_INGEST_KEY"),
	}
}

func getenv(key, fallback string) string {
	if value := os.Getenv(key); value != "" {
		return value
	}
	return fallback
}
