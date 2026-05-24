package main

import (
	"encoding/json"
	"testing"
)

func TestParseVaultTime(t *testing.T) {
	parsed := parseVaultTime("2026-05-22T11:51:26.144681")
	if parsed.IsZero() {
		t.Fatal("expected parsed time")
	}
	if parsed.Year() != 2026 || parsed.Month() != 5 || parsed.Day() != 22 {
		t.Fatalf("unexpected parsed time: %s", parsed)
	}
}

func TestParseReplyID(t *testing.T) {
	tests := []struct {
		name string
		raw  string
		want int64
	}{
		{name: "null", raw: "null", want: 0},
		{name: "number", raw: "538503", want: 538503},
		{name: "id object", raw: `{"id":538503}`, want: 538503},
		{name: "post id object", raw: `{"postId":538503}`, want: 538503},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := parseReplyID(json.RawMessage(tt.raw))
			if got != tt.want {
				t.Fatalf("parseReplyID(%s) = %d, want %d", tt.raw, got, tt.want)
			}
		})
	}
}
