package analytics

import (
	"bytes"
	"context"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"
)

type fakeStore struct {
	events []VoiceEvent
}

func (s *fakeStore) InsertVoiceEvents(_ context.Context, events []VoiceEvent) error {
	s.events = append(s.events, events...)
	return nil
}

func TestHandlerAcceptsBatch(t *testing.T) {
	store := &fakeStore{}
	handler := NewHandler(store, "secret")
	handler.now = func() time.Time { return time.Date(2026, 5, 24, 12, 0, 0, 0, time.UTC) }

	req := httptest.NewRequest(http.MethodPost, "/v1/analytics/voice/events", bytes.NewBufferString(`{
		"events": [
			{"eventType": "participant_joined", "roomId": "voice-1", "metadata": {"source": "test"}}
		]
	}`))
	req.Header.Set("Authorization", "Bearer secret")
	rec := httptest.NewRecorder()

	handler.ServeHTTP(rec, req)

	if rec.Code != http.StatusAccepted {
		t.Fatalf("status = %d, body = %s", rec.Code, rec.Body.String())
	}
	if len(store.events) != 1 {
		t.Fatalf("stored events = %d, want 1", len(store.events))
	}
	if store.events[0].OccurredAt.IsZero() {
		t.Fatal("expected default occurredAt")
	}
	if store.events[0].EventID == "" {
		t.Fatal("expected generated eventId")
	}
}

func TestHandlerRejectsMissingAuth(t *testing.T) {
	handler := NewHandler(&fakeStore{}, "secret")
	req := httptest.NewRequest(http.MethodPost, "/v1/analytics/voice/events", bytes.NewBufferString(`{"events":[]}`))
	rec := httptest.NewRecorder()

	handler.ServeHTTP(rec, req)

	if rec.Code != http.StatusUnauthorized {
		t.Fatalf("status = %d, want %d", rec.Code, http.StatusUnauthorized)
	}
}

func TestHandlerRejectsMissingRoomID(t *testing.T) {
	handler := NewHandler(&fakeStore{}, "")
	req := httptest.NewRequest(http.MethodPost, "/v1/analytics/voice/events", bytes.NewBufferString(`{
		"events": [{"eventType": "participant_joined"}]
	}`))
	rec := httptest.NewRecorder()

	handler.ServeHTTP(rec, req)

	if rec.Code != http.StatusBadRequest {
		t.Fatalf("status = %d, want %d", rec.Code, http.StatusBadRequest)
	}
}
