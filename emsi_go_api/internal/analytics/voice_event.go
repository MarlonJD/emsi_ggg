package analytics

import (
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"strings"
	"time"
)

const MaxVoiceEventBatchSize = 100

type VoiceEvent struct {
	EventID            string          `json:"eventId"`
	EventType          string          `json:"eventType"`
	OccurredAt         time.Time       `json:"occurredAt"`
	RoomID             string          `json:"roomId"`
	UserID             *int64          `json:"userId,omitempty"`
	ParticipantID      string          `json:"participantId"`
	SessionID          string          `json:"sessionId"`
	Platform           string          `json:"platform"`
	AppVersion         string          `json:"appVersion"`
	DeviceModel        string          `json:"deviceModel"`
	OSVersion          string          `json:"osVersion"`
	NetworkType        string          `json:"networkType"`
	Region             string          `json:"region"`
	Country            string          `json:"country"`
	City               string          `json:"city"`
	MediaMode          string          `json:"mediaMode"`
	AudioEnabled       *bool           `json:"audioEnabled,omitempty"`
	VideoEnabled       *bool           `json:"videoEnabled,omitempty"`
	ScreenShareEnabled *bool           `json:"screenShareEnabled,omitempty"`
	TURNRelayed        *bool           `json:"turnRelayed,omitempty"`
	ReconnectCount     *int            `json:"reconnectCount,omitempty"`
	ConnectionState    string          `json:"connectionState"`
	FailureReason      string          `json:"failureReason"`
	DurationMS         *int64          `json:"durationMs,omitempty"`
	RTTMS              *int            `json:"rttMs,omitempty"`
	JitterMS           *int            `json:"jitterMs,omitempty"`
	PacketLossPct      *float64        `json:"packetLossPct,omitempty"`
	InboundBitrateBPS  *int64          `json:"inboundBitrateBps,omitempty"`
	OutboundBitrateBPS *int64          `json:"outboundBitrateBps,omitempty"`
	Metadata           json.RawMessage `json:"metadata,omitempty"`
}

type VoiceEventBatch struct {
	Events []VoiceEvent `json:"events"`
}

func NormalizeVoiceEvents(events []VoiceEvent, now time.Time) ([]VoiceEvent, error) {
	if len(events) == 0 {
		return nil, fmt.Errorf("events is required")
	}
	if len(events) > MaxVoiceEventBatchSize {
		return nil, fmt.Errorf("events cannot contain more than %d items", MaxVoiceEventBatchSize)
	}

	normalized := make([]VoiceEvent, len(events))
	for i, event := range events {
		event.EventID = strings.TrimSpace(event.EventID)
		event.EventType = strings.TrimSpace(event.EventType)
		event.RoomID = strings.TrimSpace(event.RoomID)
		event.ParticipantID = strings.TrimSpace(event.ParticipantID)
		event.SessionID = strings.TrimSpace(event.SessionID)

		if event.EventID == "" {
			event.EventID = newEventID(now)
		}
		if event.EventType == "" {
			return nil, fmt.Errorf("events[%d].eventType is required", i)
		}
		if len(event.EventType) > 100 {
			return nil, fmt.Errorf("events[%d].eventType is too long", i)
		}
		if event.RoomID == "" {
			return nil, fmt.Errorf("events[%d].roomId is required", i)
		}
		if event.OccurredAt.IsZero() {
			event.OccurredAt = now
		}
		if len(event.Metadata) == 0 || string(event.Metadata) == "null" {
			event.Metadata = json.RawMessage(`{}`)
		}
		if !json.Valid(event.Metadata) {
			return nil, fmt.Errorf("events[%d].metadata must be valid JSON", i)
		}

		normalized[i] = event
	}

	return normalized, nil
}

func newEventID(now time.Time) string {
	var b [12]byte
	if _, err := rand.Read(b[:]); err != nil {
		return fmt.Sprintf("voice-%d", now.UnixNano())
	}
	return "voice-" + hex.EncodeToString(b[:])
}
