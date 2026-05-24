.PHONY: test migrate run import-vault

test:
	go test ./...

migrate:
	go run ./cmd/migrate

run:
	go run ./cmd/api

import-vault:
	go run ./cmd/import-vault -channels ../emsi_data_vault/raw/emsi_channels_full.json -posts ../emsi_data_vault/raw/emsi_posts_all.jsonl
