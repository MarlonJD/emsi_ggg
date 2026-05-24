package httpapi

import (
	"context"
	"database/sql"
	"encoding/json"
	"net/http"
	"time"

	"emsi_go_api/internal/analytics"
	"emsi_go_api/internal/config"
)

func NewHandler(cfg config.Config, db *sql.DB) http.Handler {
	mux := http.NewServeMux()

	var store analytics.VoiceEventStore
	if db != nil {
		store = analytics.NewPostgresStore(db)
	}

	mux.HandleFunc("GET /healthz", health)
	mux.HandleFunc("GET /readyz", ready(db))
	mux.Handle("/v1/analytics/voice/events", analytics.NewHandler(store, cfg.TelemetryIngestKey))

	return requestTimeout(mux)
}

func health(w http.ResponseWriter, _ *http.Request) {
	writeJSON(w, http.StatusOK, map[string]string{"status": "ok"})
}

func ready(db *sql.DB) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		if db == nil {
			writeJSON(w, http.StatusServiceUnavailable, map[string]string{"status": "not_ready", "reason": "database_not_configured"})
			return
		}

		ctx, cancel := context.WithTimeout(r.Context(), 2*time.Second)
		defer cancel()
		if err := db.PingContext(ctx); err != nil {
			writeJSON(w, http.StatusServiceUnavailable, map[string]string{"status": "not_ready", "reason": "database_unreachable"})
			return
		}
		writeJSON(w, http.StatusOK, map[string]string{"status": "ready"})
	}
}

func requestTimeout(next http.Handler) http.Handler {
	return http.TimeoutHandler(next, 10*time.Second, `{"error":"request_timeout"}`)
}

func writeJSON(w http.ResponseWriter, status int, value any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(value)
}
