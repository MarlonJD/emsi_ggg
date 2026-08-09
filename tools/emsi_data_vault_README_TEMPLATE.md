# EMSI Data Vault Kullanım Kılavuzu

Bu klasör, EMSI içindeki erişilebilir post arşivinin ham ve raporlamaya hazır yerel kopyasıdır. Amaç iki şeyi birlikte sağlamak: hiçbir ham veriyi kaybetmeden saklamak ve rapor üretirken hızlı sorgulanabilir bir model sunmak.

Vault build'i profil API arşivi verildiğinde profil kayıtlarını da SQLite Data Vault'a işler. Profil arşivi doğrudan tanımlayıcı alanlar içerdiğinden SQLite ve ham profil dosyası yerelde 600 izinleriyle tutulmalıdır.

## Dosyalar

- `emsi_posts_vault.sqlite`: Ana SQLite veritabanı. Ham tablolar, Data Vault 2.0 tarzı hub/link/satellite tabloları ve raporlama view'ları içerir.
- `raw/emsi_posts_all.jsonl`: Ham post export'u. Her satır bir JSON post objesidir.
- `raw/emsi_posts_all.jsonl.gz`: Ham post export'unun sıkıştırılmış kopyası.
- `raw/emsi_channels_full.json`: Kanal listesinin ham API yanıtı.
- `raw/emsi_crawl_summary.json`: Crawl özeti.
- `raw/emsi_profiles_all.jsonl.gz`: Orijinal `/User/get-user-info` profil yanıtlarının kayıpsız, sıkıştırılmış kopyası. İletişim alanları içerdiği için dosya 600 izinleriyle tutulur.
- `exports/*.csv`: En sık kullanılacak view'ların CSV export'ları.
- `manifest.json`: Vault build sayıları ve build zamanı.

## Hızlı Başlangıç

SQLite ile aç:

```sh
sqlite3 emsi_data_vault/emsi_posts_vault.sqlite
```

Tek sorgu çalıştır:

```sh
sqlite3 emsi_data_vault/emsi_posts_vault.sqlite \
  "select count(*) from v_posts_flat;"
```

GUI ile açmak için `emsi_posts_vault.sqlite` dosyasını DB Browser for SQLite, TablePlus, DBeaver veya benzeri bir araçla açabilirsin.

## En Kullanışlı View'lar

`v_posts_flat`: Raporlamada ana başlangıç noktası. Her satır bir posttur.

Önemli kolonlar:

- `post_id`: Post id.
- `create_date`, `create_day`: Zaman bilgisi.
- `user_id`, `username`: Yazarı.
- `channel_id_read_from`, `channel_name`: Postun çekildiği kanal.
- `reply_to_post_id`: Reply ise parent post id.
- `content`: Post metni.
- `attachment_url`: Varsa medya/dosya linki.
- `emoji_total`: Post üzerindeki toplam reaction sayısı.
- `user_mention_count`, `channel_mention_count`, `event_mention_count`: Mention sayıları.

`v_channel_post_counts`: Kanal bazında hacim, kullanıcı sayısı, tarih aralığı ve reaction toplamı.

`v_city_posts`: Kanal adlarından çıkarılmış kaba şehir kırılımı. İstanbul, İzmir, Ankara, Kocaeli, Diğer Şehirler ve Genel / şehir dışı olarak bucket'lar.

`v_daily_posts`: Günlük aktivite zaman serisi.

`v_user_post_counts`: Kullanıcı bazında post hacmi.

`v_emoji_counts`: Emoji/reaction tipi bazında toplam reaction.

`v_posts_with_mentions`: Post metni + mention edilen kullanıcı/kanal/etkinlik adları.

`v_user_profiles`: Orijinal profil API’sinden alınan son profil satellite kaydı. Ham iletişim alanları içerir; raporlamada erişimi kısıtlı tutulmalıdır.

## Ham ve Data Vault Tabloları

Ham tablolar:

- `raw_posts`: API'den gelen postların normalize edilmiş kolonları ve `raw_json` ile kayıpsız ham hali.
- `raw_channels`: Kanal listesinin normalize edilmiş kolonları ve `raw_json`.
- `raw_crawl_summary`: Crawl metadatası.
- `raw_user_profiles`: Profil API envelope'larının normalize edilmiş metadata'sı, `data_json` ve kayıpsız `raw_json` alanları.
- `post_emojis`, `post_user_mentions`, `post_channel_mentions`, `post_event_mentions`: Post alt listeleri.

Data Vault 2.0 tarzı tablolar:

- Hubs: `hub_post`, `hub_user`, `hub_channel`, `hub_event`, `hub_emoji`.
- Links: `link_post_author`, `link_post_channel`, `link_post_reply`, `link_post_user_mention`, `link_post_channel_mention`, `link_post_event_mention`, `link_post_emoji`.
- Satellites: `sat_post_content`, `sat_user_profile`, `sat_channel_details`, `sat_event_details`, `sat_emoji_details`.

`sat_user_profile`, API profil alanlarını (doğum günü, şehir, vocation, görünürlük bayrakları, iletişim alanları ve `raw_json`) hashdiff'li satellite kayıtları olarak saklar.

Pratikte raporlar için önce view'ları kullan. Data Vault tabloları daha çok izlenebilirlik, ilişki modelleme ve sonradan yeni kaynak ekleme için var.

## Hazır Analiz Sorguları

Top 20 kanal:

```sql
select *
from v_channel_post_counts
limit 20;
```

Şehir kırılımı:

```sql
select *
from v_city_posts;
```

Günlük aktivite:

```sql
select post_day, post_count, unique_users, active_channels
from v_daily_posts
order by post_day;
```

En çok reaction alan postlar:

```sql
select post_id, create_date, channel_name, username, emoji_total, content
from v_posts_flat
order by emoji_total desc
limit 50;
```

En çok kullanılan reaction'lar:

```sql
select emoji_key, unified, posts_with_emoji, reaction_count
from v_emoji_counts
limit 50;
```

Şikayet/problem kelimeleriyle ilk tarama:

```sql
select post_id, create_date, channel_name, username, content
from v_posts_flat
where lower(content) like '%sorun%'
   or lower(content) like '%hata%'
   or lower(content) like '%şikayet%'
   or lower(content) like '%sikayet%'
   or lower(content) like '%iade%'
   or lower(content) like '%iptal%'
   or lower(content) like '%gelmiyor%'
   or lower(content) like '%göremiyorum%'
   or lower(content) like '%goremiyorum%'
order by create_date desc
limit 200;
```

Şikayetleri kanal bazında say:

```sql
select channel_name, count(*) as matched_posts
from v_posts_flat
where lower(content) like '%sorun%'
   or lower(content) like '%hata%'
   or lower(content) like '%şikayet%'
   or lower(content) like '%sikayet%'
   or lower(content) like '%iade%'
   or lower(content) like '%iptal%'
   or lower(content) like '%gelmiyor%'
group by channel_name
order by matched_posts desc
limit 30;
```

Beğenilen/pozitif sinyaller için reaction yoğunluğu:

```sql
select channel_name,
       count(*) as post_count,
       sum(emoji_total) as reaction_total,
       round(1.0 * sum(emoji_total) / count(*), 2) as reactions_per_post
from v_posts_flat
group by channel_name
having post_count >= 100
order by reactions_per_post desc
limit 30;
```

Etkinlik mention'ları:

```sql
select mentioned_events, count(*) as post_count
from v_posts_with_mentions
where mentioned_events is not null
group by mentioned_events
order by post_count desc
limit 50;
```

Bir kelimeyi ham JSONL içinde hızlı ara:

```sh
rg -i "iade|iptal|sorun|hata" emsi_data_vault/raw/emsi_posts_all.jsonl
```

## CSV Export'ları

- `exports/posts_flat.csv`: Post seviyesinde ana tablo.
- `exports/channel_post_counts.csv`: Kanal özetleri.
- `exports/city_post_counts.csv`: Şehir özetleri.
- `exports/daily_posts.csv`: Günlük aktivite.
- `exports/emoji_counts_top500.csv`: İlk 500 reaction/emoji.

CSV'ler hızlı bakış için iyi. Büyük ve esnek analizlerde SQLite kullanmak daha rahat olur.

## Yeniden Build Etmek

Crawl dosyaları `/private/tmp` altında duruyorsa:

```sh
python3 tools/build_emsi_data_vault.py
```

Farklı kaynak dosyasıyla build:

```sh
python3 tools/build_emsi_data_vault.py \
  --posts /path/to/posts.jsonl \
  --channels /path/to/channels.json \
  --crawl-summary /path/to/crawl_summary.json \
  --profiles /path/to/emsi_profiles_all.jsonl.gz \
  --output /path/to/emsi_data_vault
```

## Veri Kapsamı ve Sınırlar

- Build edilen post sayısı: `{posts}`.
- Kanal sayısı: `{channels}`.
- Kullanıcı sayısı: `{users}`.
- Profil snapshot sayısı: `{profiles}`.
- Profil alanı sayısı: `{profile_fields}`.
- Mention edilen etkinlik sayısı: `{events}`.
- Emoji/reaction tipi sayısı: `{emojis}`.
- Build zamanı: `{built_at}`.
- `Admin/get-all-feedbacks` ve `Admin/get-active-feedbacks` endpointleri mevcut token ile `403` döndüğü için resmi feedback kayıtları bu vault'a dahil değildir.
- Şehir kırılımı şu an kanal adından çıkarılır. Daha hassas şehir raporu için event/city metadatası veya kullanıcı profili datası ayrıca eklenebilir.
- Vault içinde Authorization token saklanmaz.
