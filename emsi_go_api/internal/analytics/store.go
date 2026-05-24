package analytics

import (
	"context"
	"database/sql"
	"fmt"
)

type VoiceEventStore interface {
	InsertVoiceEvents(ctx context.Context, events []VoiceEvent) error
}

type PostgresStore struct {
	db *sql.DB
}

func NewPostgresStore(db *sql.DB) *PostgresStore {
	return &PostgresStore{db: db}
}

func (s *PostgresStore) InsertVoiceEvents(ctx context.Context, events []VoiceEvent) error {
	if s == nil || s.db == nil {
		return fmt.Errorf("analytics store is not configured")
	}
	if len(events) == 0 {
		return nil
	}

	tx, err := s.db.BeginTx(ctx, nil)
	if err != nil {
		return err
	}
	defer func() {
		if err != nil {
			_ = tx.Rollback()
		}
	}()

	stmt, err := tx.PrepareContext(ctx, `
		INSERT INTO analytics.voice_room_events (
			event_id,
			event_type,
			occurred_at,
			room_id,
			user_id,
			participant_id,
			session_id,
			platform,
			app_version,
			device_model,
			os_version,
			network_type,
			region,
			country,
			city,
			media_mode,
			audio_enabled,
			video_enabled,
			screen_share_enabled,
			turn_relayed,
			reconnect_count,
			connection_state,
			failure_reason,
			duration_ms,
			rtt_ms,
			jitter_ms,
			packet_loss_pct,
			inbound_bitrate_bps,
			outbound_bitrate_bps,
			metadata
		)
		VALUES (
			$1, $2, $3, $4, $5, $6, $7, $8, $9, $10,
			$11, $12, $13, $14, $15, $16, $17, $18, $19, $20,
			$21, $22, $23, $24, $25, $26, $27, $28, $29, $30
		)
		ON CONFLICT (event_id) DO NOTHING
	`)
	if err != nil {
		return err
	}
	defer stmt.Close()

	for _, event := range events {
		if _, err = stmt.ExecContext(
			ctx,
			event.EventID,
			event.EventType,
			event.OccurredAt,
			event.RoomID,
			event.UserID,
			event.ParticipantID,
			event.SessionID,
			event.Platform,
			event.AppVersion,
			event.DeviceModel,
			event.OSVersion,
			event.NetworkType,
			event.Region,
			event.Country,
			event.City,
			event.MediaMode,
			event.AudioEnabled,
			event.VideoEnabled,
			event.ScreenShareEnabled,
			event.TURNRelayed,
			event.ReconnectCount,
			event.ConnectionState,
			event.FailureReason,
			event.DurationMS,
			event.RTTMS,
			event.JitterMS,
			event.PacketLossPct,
			event.InboundBitrateBPS,
			event.OutboundBitrateBPS,
			[]byte(event.Metadata),
		); err != nil {
			return err
		}
	}

	if err = tx.Commit(); err != nil {
		return err
	}
	return nil
}
