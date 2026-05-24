package analytics

import (
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"strings"
	"time"
)

type Handler struct {
	store     VoiceEventStore
	ingestKey string
	now       func() time.Time
}

func NewHandler(store VoiceEventStore, ingestKey string) *Handler {
	return &Handler{
		store:     store,
		ingestKey: ingestKey,
		now:       func() time.Time { return time.Now().UTC() },
	}
}

func (h *Handler) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		writeJSON(w, http.StatusMethodNotAllowed, map[string]string{"error": "method_not_allowed"})
		return
	}
	if !h.authorized(r) {
		writeJSON(w, http.StatusUnauthorized, map[string]string{"error": "unauthorized"})
		return
	}
	if h.store == nil {
		writeJSON(w, http.StatusServiceUnavailable, map[string]string{"error": "analytics_store_not_configured"})
		return
	}

	events, err := decodeVoiceEvents(r)
	if err != nil {
		writeJSON(w, http.StatusBadRequest, map[string]string{"error": err.Error()})
		return
	}

	events, err = NormalizeVoiceEvents(events, h.now())
	if err != nil {
		writeJSON(w, http.StatusBadRequest, map[string]string{"error": err.Error()})
		return
	}

	if err := h.store.InsertVoiceEvents(r.Context(), events); err != nil {
		writeJSON(w, http.StatusInternalServerError, map[string]string{"error": "store_failed"})
		return
	}

	writeJSON(w, http.StatusAccepted, map[string]any{"accepted": len(events)})
}

func (h *Handler) authorized(r *http.Request) bool {
	if h.ingestKey == "" {
		return true
	}
	const prefix = "Bearer "
	auth := r.Header.Get("Authorization")
	if !strings.HasPrefix(auth, prefix) {
		return false
	}
	return strings.TrimPrefix(auth, prefix) == h.ingestKey
}

func decodeVoiceEvents(r *http.Request) ([]VoiceEvent, error) {
	defer r.Body.Close()

	var raw map[string]json.RawMessage
	decoder := json.NewDecoder(io.LimitReader(r.Body, 1<<20))
	decoder.DisallowUnknownFields()
	if err := decoder.Decode(&raw); err != nil {
		return nil, err
	}

	if batchRaw, ok := raw["events"]; ok {
		var batch VoiceEventBatch
		if err := json.Unmarshal(batchRaw, &batch.Events); err != nil {
			return nil, err
		}
		return batch.Events, nil
	}

	var event VoiceEvent
	body, err := json.Marshal(raw)
	if err != nil {
		return nil, err
	}
	if err := json.Unmarshal(body, &event); err != nil {
		return nil, err
	}
	if event.EventType == "" && event.RoomID == "" {
		return nil, errors.New("events is required")
	}
	return []VoiceEvent{event}, nil
}

func writeJSON(w http.ResponseWriter, status int, value any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(value)
}
