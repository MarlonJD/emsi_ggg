# EMSI GGG Data Package

Bu repo EMSI veri kasasi, rapor ciktilari ve bunlari yeniden uretmeye yarayan yardimci araclari icerir.

## Icerik

- `emsi_data_vault/`: Sıkıştırılmış ham post export'u, kanal/crawl ham dosyalari, CSV export'lari ve manifest.
- `reports/`: PDF raporlar, grafikler, preview sayfalari, Instagram slide ciktilari ve analiz notlari.
- `tools/`: Data vault ve rapor uretim scriptleri.
- `emsi_go_api/`: PostgreSQL migration, vault import ve telemetry API baslangic servisi.

## Buyuk Dosyalar

GitHub normal git push'ta tek dosya icin 100 MB limit uyguladigi icin su yerel dosyalar bu upload paketine konmadi:

- `emsi_data_vault/emsi_posts_vault.sqlite` - 849 MB
- `emsi_data_vault/raw/emsi_posts_all.jsonl` - 161 MB

Ham post verisinin sıkıştırılmış kopyası repo icindedir:

```sh
gunzip -k emsi_data_vault/raw/emsi_posts_all.jsonl.gz
```

SQLite vault'u yeniden uretmek icin:

```sh
python3 tools/build_emsi_data_vault.py \
  --posts emsi_data_vault/raw/emsi_posts_all.jsonl \
  --channels emsi_data_vault/raw/emsi_channels_full.json \
  --crawl-summary emsi_data_vault/raw/emsi_crawl_summary.json \
  --output emsi_data_vault
```

Vault icinde Authorization token saklanmaz.
