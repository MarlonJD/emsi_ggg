# EMSI GGG Data Package

Bu repo EMSI veri kasasi, rapor ciktilari ve bunlari yeniden uretmeye yarayan yardimci araclari icerir.

## Icerik

- `emsi_data_vault/`: Sıkıştırılmış ham post/profil export'ları, kanal/crawl ham dosyaları, SQLite Data Vault, CSV export'ları ve manifest.
- `reports/`: PDF raporlar, grafikler, preview sayfalari, Instagram slide ciktilari ve analiz notlari.
- `tools/`: Data vault ve rapor uretim scriptleri.
- `emsi_go_api/`: PostgreSQL migration, vault import ve telemetry API baslangic servisi.

## EMSI API token (yerel makine)

EMSI API tokeni repoda tutulmaz. Bu makinede, sadece kullanıcının okuyabileceği
şekilde aşağıdaki dosyada saklanır:

```text
/private/tmp/emsi_api_token
```

Dosya izinlerini doğrulamak için:

```sh
stat -f '%Sp %N' /private/tmp/emsi_api_token
```

Mevcut zsh oturumuna yüklemek için:

```sh
export EMSI_API_TOKEN="$(< /private/tmp/emsi_api_token)"
```

Token değerini, kullanıcı adını veya parolayı repoya, commitlere, loglara ya da
rapor çıktılarının içine yazmayın. Dosya yoksa EMSI login akışıyla yeni token
alın ve yine bu konumda `chmod 600` ile saklayın.

## Buyuk Dosyalar

GitHub normal git push'ta tek dosya icin 100 MB limit uyguladigi icin su yerel dosyalar bu upload paketine konmadi:

- `emsi_data_vault/emsi_posts_vault.sqlite` - 849 MB
- `emsi_data_vault/raw/emsi_posts_all.jsonl` - 161 MB

Ham post verisinin sıkıştırılmış kopyası repo icindedir:

```sh
gunzip -k emsi_data_vault/raw/emsi_posts_all.jsonl.gz
```

Orijinal profil API yanıtları da `emsi_data_vault/raw/emsi_profiles_all.jsonl.gz` içinde tutulur. Bu arşiv doğum günü, iletişim ve diğer profil alanlarını içerir; dosya paylaşılmadan önce erişim izinleri kontrol edilmelidir.

SQLite vault'u yeniden uretmek icin:

```sh
python3 tools/build_emsi_data_vault.py \
  --posts emsi_data_vault/raw/emsi_posts_all.jsonl \
  --channels emsi_data_vault/raw/emsi_channels_full.json \
  --crawl-summary emsi_data_vault/raw/emsi_crawl_summary.json \
  --profiles emsi_data_vault/raw/emsi_profiles_all.jsonl.gz \
  --output emsi_data_vault
```

Vault icinde Authorization token saklanmaz.
