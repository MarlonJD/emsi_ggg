# Emsi Go API

Bu klasor, mevcut istemciyi tek seferde koparmadan yeni `v2` API, telemetry toplama ve veri migration isleri icin baslangic altyapisidir.

## Hedef

- PostgreSQL uzerinde `app` ve `analytics` schema'larini hazirlamak.
- Voice/WebRTC eventlerini toplamaya baslamak.
- `emsi_data_vault` icindeki mevcut kanal/post verisini yeni tablolara idempotent sekilde import etmek.
- Post/reply/channel/voice endpointleri icin sade bir Go servis temeli saglamak.

## Calistirma

```sh
cd emsi_go_api
go mod tidy
DATABASE_URL='postgres://user:pass@localhost:5432/emsi?sslmode=disable' go run ./cmd/migrate
DATABASE_URL='postgres://user:pass@localhost:5432/emsi?sslmode=disable' go run ./cmd/api
```

Opsiyonel telemetry korumasi:

```sh
TELEMETRY_INGEST_KEY='dev-secret' go run ./cmd/api
```

Bu durumda client `Authorization: Bearer dev-secret` gondermelidir.

## Voice telemetry endpoint

```http
POST /v1/analytics/voice/events
Content-Type: application/json
Authorization: Bearer dev-secret
```

```json
{
  "events": [
    {
      "eventId": "ios-join-001",
      "eventType": "participant_joined",
      "occurredAt": "2026-05-24T12:00:00Z",
      "roomId": "voice-15401",
      "userId": 6878,
      "participantId": "livekit-participant-id",
      "sessionId": "voice-session-id",
      "platform": "ios",
      "appVersion": "1.0.0",
      "networkType": "wifi",
      "region": "eu-central-1",
      "mediaMode": "audio",
      "audioEnabled": true,
      "videoEnabled": false,
      "screenShareEnabled": false,
      "turnRelayed": false,
      "metadata": {
        "livekitRoom": "voice-15401"
      }
    }
  ]
}
```

## Veri import

Migration dosyalarini calistirdiktan sonra:

```sh
DATABASE_URL='postgres://user:pass@localhost:5432/emsi?sslmode=disable' \
go run ./cmd/import-vault \
  -channels ../emsi_data_vault/raw/emsi_channels_full.json \
  -posts ../emsi_data_vault/raw/emsi_posts_all.jsonl
```

Dry-run:

```sh
go run ./cmd/import-vault -dry-run -limit 1000
```

## Notlar

- `app` schema urun datasidir: user, channel, post, reaction.
- `analytics` schema append-only olcum datasidir.
- Ilk asamada ayri analytics veritabani acilmadi; production DB yorulursa telemetry ClickHouse/BigQuery/Timestream gibi ayri bir sisteme tasinabilir.
- LiveKit metrikleri icin ham eventler kisitli sure tutulup gunluk aggregate tablolar uzun sure saklanmalidir.
