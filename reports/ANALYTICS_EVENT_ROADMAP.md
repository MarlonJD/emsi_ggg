# EMSI Analytics Event Roadmap

Bu dokumanin amaci, mevcut data vault'un ustune feed, kisi bazli analiz, kanal analizi ve sosyal graph icin hangi analytics event'lerinin hangi sirayla eklenmesini onermektir.

Mevcut vault guclu oldugu yerler:

- Kim hangi postu yazdi?
- Post hangi kanalda yazildi?
- Post kac reaction aldi?
- Mention, kanal mention ve event mention var mi?
- Kanal/gun/kullanici bazli post hacmi nasil?

Eksik kalan kritik alanlar:

- Kullanici hangi postu gordu ama tepki vermedi?
- Hangi kanalda kac dakika gecirdi?
- Sesli odada kimlerle ayni anda bulundu?
- Feed'de hangi icerikler gosterildi, hangileri ise yaradi?
- Reaction'i kim, ne zaman, hangi emoji ile verdi?

Bu yuzden ilk hedef "daha cok veri" degil, feed modelini ve analizleri gercekten besleyecek en kucuk davranis sinyali setini toplamaktir.

---

## Temel Ilkeler

1. **Event'ler immutable olmali.** Gonderilen event sonradan update edilmemeli; duzeltme gerekiyorsa yeni event gelmeli.
2. **Her event version'li olmali.** `event_version` zorunlu alan olmali.
3. **PII ayrilmali.** Analytics event'leri mumkunse `user_hash` tasimali; gercek kullanici eslesmesi ayri ve kontrollu yerde tutulmali.
4. **DM/voice icerigi toplanmamali.** DM icin sadece metadata, voice icin sadece sure/katilim/konusma aggregate'i tutulmali.
5. **Batch gonderim yapilmali.** `post_impression` gibi yuksek hacimli event'ler client tarafinda buffer'lanip toplu gonderilmeli.
6. **Ham event retention sinirli olmali.** Ham event'ler 90-180 gun tutulup sonrasinda aggregate feature tablolarina indirgenmeli.
7. **Opt-out hazir olmali.** Feed personalization, voice analytics, profile view gibi alanlar ayri kapatilabilir olmali.

---

## Ortak Event Semasi

Tum event'ler ayni zarfla gonderilmeli:

```json
{
  "event_id": "uuid",
  "event_name": "post_impression",
  "event_version": 1,
  "user_hash": "hashed_user_id",
  "session_id": "uuid",
  "occurred_at": "2026-05-23T12:30:00Z",
  "client": {
    "platform": "ios",
    "app_version": "1.2.3",
    "os_version": "iOS 18.5",
    "device_model": "iPhone",
    "locale": "tr-TR",
    "timezone": "Europe/Istanbul"
  },
  "context": {
    "screen": "channel_feed",
    "previous_screen": "home",
    "ab_variants": {
      "feed_ranker": "control"
    }
  },
  "payload": {}
}
```

Zorunlu base alanlar:

- `event_id`
- `event_name`
- `event_version`
- `user_hash`
- `session_id`
- `occurred_at`
- `client.platform`
- `client.app_version`

---

## MVP Event Seti

MVP hedefi: 2-3 haftada feed kalitesi, kanal ilgisi, aktif/pasif kullanici ayrimi ve voice sosyal graph icin minimum veri toplamak.

### 1. `app_session_started`

Kullanici uygulamayi aktif kullanim oturumuna basladiginda gonderilir.

Payload:

```json
{
  "entry_source": "push/direct/deeplink",
  "initial_screen": "home",
  "network_type": "wifi/cellular/unknown"
}
```

Ne ise yarar:

- Gunluk/haftalik aktif oturum sayisi
- Kullanici bazli aktif saat dagilimi
- Push veya deeplink ile gelen kullanici ayrimi
- Retention ve churn analizinin temeli

### 2. `app_session_ended`

Uygulama background'a dusunce veya oturum kapaninca gonderilir. Crash/kill durumlari icin son bilinen heartbeat'ten sure hesaplanabilir.

Payload:

```json
{
  "duration_sec": 642,
  "screens_visited": ["home", "channel_feed", "voice_room"],
  "ended_reason": "background/logout/timeout"
}
```

Ne ise yarar:

- Toplam aktif sure
- Kisa ac-kapa kullanimlar
- Session basina ekran sayisi
- Kullanici segmentleri: hizli bakan, uzun takilan, gece aktif olan

### 3. `channel_session_started`

Kullanici bir metin kanalina girdiginde gonderilir.

Payload:

```json
{
  "channel_id": 24001,
  "source": "home/search/notification/channel_list",
  "unread_count_on_enter": 12
}
```

Ne ise yarar:

- Kanal giris frekansi
- Hangi giris kaynaklari kanal ziyaretine donusuyor?
- Okunmamis sayisi ile ziyaret davranisi korelasyonu

### 4. `channel_session_ended`

Kullanici kanaldan ayrildiginda veya uygulama background'a dustugunde gonderilir.

Payload:

```json
{
  "channel_id": 24001,
  "duration_sec": 245,
  "posts_seen": 38,
  "max_scroll_depth_pct": 74,
  "comments_written": 1,
  "reactions_added": 3
}
```

Ne ise yarar:

- Kisi bazli "ev kanali"
- Kanal yapiskanligi
- Pasif okuyan vs aktif yazan ayrimi
- Kanal basina ortalama session suresi

### 5. `post_impression`

Bir post ekranda anlamli sekilde gorundugunde gonderilir. Hacim yuksek olacagi icin batch'lenmeli. MVP icin kural: post en az %50 gorunur ve en az 1 saniye ekranda kalirsa impression say.

Payload:

```json
{
  "post_id": 538503,
  "channel_id": 24004,
  "surface": "home_feed/channel_feed/search_result",
  "rank": 7,
  "visible_pct": 82,
  "dwell_ms": 4200,
  "impression_id": "uuid"
}
```

Ne ise yarar:

- Kullanici neyi gordu ama tepki vermedi?
- Gercek okuma/ilgilenme sinyali
- Feed siralama kalitesi
- Post basina impression -> reaction/comment donusumu

### 6. `reaction_added`

Kullanici bir posta emoji/reaction verdiginde gonderilir. Mevcut vault aggregate reaction'i biliyor; feed icin actor-level reaction gerekir.

Payload:

```json
{
  "post_id": 538503,
  "channel_id": 24004,
  "emoji_id": 509,
  "emoji_key": "blue_heart",
  "time_since_post_sec": 1800,
  "surface": "channel_feed"
}
```

Ne ise yarar:

- Kisi bazli emoji tercihleri
- Reaction hizi
- Post goruldu -> reaction verildi donusumu
- Feed icin pozitif feedback

### 7. `reaction_removed`

Kullanici reaction'i geri aldiginda gonderilir.

Payload:

```json
{
  "post_id": 538503,
  "channel_id": 24004,
  "emoji_id": 509,
  "emoji_key": "blue_heart",
  "removed_after_sec": 45
}
```

Ne ise yarar:

- Yanlis/geri alinan tepkiler
- Reaction kalitesi
- Spam veya accidental tap temizligi

### 8. `voice_session_started`

Kullanici sesli odaya girdiginde gonderilir.

Payload:

```json
{
  "voice_channel_id": 1201,
  "parent_channel_id": 24001,
  "peers_present_count": 5,
  "peers_present_hashes": ["hash_a", "hash_b"]
}
```

Ne ise yarar:

- Voice oda giris frekansi
- Kullanici kimlerle ayni anda odaya giriyor?
- Voice sosyal graph'in baslangici

### 9. `voice_session_ended`

Kullanici sesli odadan ayrildiginda gonderilir.

Payload:

```json
{
  "voice_channel_id": 1201,
  "parent_channel_id": 24001,
  "duration_sec": 1890,
  "spoke_sec": 240,
  "muted_sec": 600,
  "peers_overlap": [
    { "user_hash": "hash_a", "overlap_sec": 1720 },
    { "user_hash": "hash_b", "overlap_sec": 640 }
  ]
}
```

Ne ise yarar:

- Toplam sesli kanal dakikasi
- Kim kiminle ne kadar beraberdi?
- Dinleyici/konusmaci profili
- Yakin arkadas ve grup tespiti

---

## MVP'den Cikacak Ilk Feature'lar

MVP event'leri ile sunlar hesaplanabilir:

| Feature | Kaynak Event'ler | Kullanim |
|---|---|---|
| `user_active_minutes_7d` | `app_session_ended` | Churn/retention |
| `user_top_channels_30d` | `channel_session_ended` | Feed ve kanal onerisi |
| `channel_stickiness_score` | `channel_session_ended` | Kanal kalite analizi |
| `post_dwell_score` | `post_impression` | Feed ranking |
| `post_conversion_rate` | `post_impression`, `reaction_added` | Icerik kalite skoru |
| `user_reaction_affinity` | `reaction_added` | Kisi ilgi profili |
| `voice_minutes_30d` | `voice_session_ended` | Voice engagement |
| `user_co_presence_score` | `voice_session_ended` | Sosyal graph |

---

## Faz 2: Feed ve Icerik Etkilesimi

MVP stabil olduktan sonra feed modelini olcmek ve optimize etmek icin eklenir.

### Event'ler

| Event | Amac | Kritik Payload |
|---|---|---|
| `feed_loaded` | Feed request sonucunu olcmek | `feed_type`, `post_ids`, `model_version`, `request_id` |
| `feed_refreshed` | Pull-to-refresh davranisi | `feed_type`, `new_posts_count` |
| `feed_scroll` | Feed derinligi | `feed_type`, `max_rank_seen`, `scroll_depth_pct` |
| `post_saved` | Degerli icerik sinyali | `post_id`, `channel_id`, `surface` |
| `post_shared` | Viral/yararli icerik sinyali | `post_id`, `share_destination` |
| `post_hidden` | Negatif feedback | `post_id`, `reason_key` |
| `post_reported` | Moderasyon sinyali | `post_id`, `reason_key` |
| `link_clicked` | Dis kaynak ilgisi | `post_id`, `url_domain` |
| `media_opened` | Gorsel/video ilgisi | `post_id`, `media_type`, `media_index` |
| `video_playback` | Video kalitesi | `post_id`, `watched_ms`, `completed` |

### Bu faz ne acar?

- Feed A/B testleri
- Pozitif/negatif feedback ile siralama
- Save/share gibi reaction disi kalite sinyalleri
- Icerik tipi bazli tercih: uzun yazi, link, gorsel, video
- "Gosterildi ama gizlendi" gibi net negatif egitim verisi

---

## Faz 3: Sosyal Graph

Kullanici yakinligi ve kisi bazli feed icin eklenir. Bu fazda privacy daha hassas oldugu icin granular opt-out onerilir.

### Event'ler

| Event | Amac | Kritik Payload |
|---|---|---|
| `profile_viewed` | Sosyal merak sinyali | `viewer_hash`, `viewed_hash`, `source` |
| `mention_clicked` | Mention ilgisi | `post_id`, `mentioned_user_hash` |
| `user_followed` | Acik ilgi | `target_user_hash` |
| `user_unfollowed` | Ilgi kaybi | `target_user_hash` |
| `user_muted` | Negatif sosyal feedback | `target_user_hash`, `scope` |
| `user_blocked` | Guvenlik/moderasyon | `target_user_hash` |
| `dm_opened` | DM ilgi frekansi | `conversation_hash` |
| `dm_sent_meta` | Yakinlik sinyali | `conversation_hash`, `message_length_bucket`, `has_media` |

### Bu faz ne acar?

- Yakin arkadas skoru
- Karsilikli / tek yonlu iliski ayrimi
- Cluster ve community detection
- "Birlikte vakit gecirdigin kisilerin postlari" feed'i
- Yeni arkadas/oda onerileri

Not: `dm_sent_meta` asla mesaj icerigi tasimamali. Sadece zaman, uzunluk bucket'i, medya var/yok gibi metadata yeterli.

---

## Faz 4: Event / Etkinlik Funnel

Etkinlik onerileri, katilim tahmini ve etkinlik ROI analizi icin eklenir.

### Event'ler

| Event | Amac | Kritik Payload |
|---|---|---|
| `event_viewed` | Etkinlik goruntulenme | `event_id`, `source`, `rank` |
| `event_interested` | Ilgi sinyali | `event_id` |
| `event_uninterested` | Negatif ilgi | `event_id`, `reason_key` |
| `event_joined` | Katilim niyeti | `event_id` |
| `event_left` | Vazgecme | `event_id`, `reason_key` |
| `event_reminder_set` | Guclu niyet | `event_id`, `remind_at` |
| `event_shared` | Sosyal yayilim | `event_id`, `share_destination` |
| `event_check_in` | Gercek katilim | `event_id`, `check_in_method` |
| `event_chat_participated` | Etkinlik etrafi sohbet | `event_id`, `message_count` |

### Bu faz ne acar?

- View -> interested -> joined -> check-in funnel
- No-show analizi
- Kisi bazli etkinlik tipi tercihi
- Sehir/mesafe bazli etkinlik performansi
- "Arkadasin katiliyor" sinyali ile etkinlik feed'i

---

## Faz 5: Arama, Kesif ve Onboarding

Cold start ve urun bosluklarini anlamak icin eklenir.

### Event'ler

| Event | Amac | Kritik Payload |
|---|---|---|
| `search_query_submitted` | Kullanici ne ariyor? | `query_normalized`, `query_length` |
| `search_result_clicked` | Sonuc kalitesi | `query_hash`, `result_type`, `result_id`, `position` |
| `search_no_result` | Icerik/oda boslugu | `query_normalized` |
| `search_abandoned` | Arama basarisizligi | `query_hash`, `duration_ms` |
| `onboarding_step_completed` | Onboarding funnel | `step_key`, `duration_sec` |
| `onboarding_step_skipped` | Surtunme | `step_key` |
| `interest_selected` | Cold start profili | `interest_tags` |
| `profile_field_updated` | Profil tamligi | `field_key`, `was_empty_before` |

### Bu faz ne acar?

- Yeni kullanici feed cold start cozumleri
- Aranip bulunamayan oda/konu/etkinlik listesi
- Onboarding drop-off noktalari
- Ilgi alanina gore ilk feed/kanal onerisi

---

## Faz 6: Bildirim ve Teknik Saglik

Retention ve urun sagligi icin eklenir.

### Event'ler

| Event | Amac | Kritik Payload |
|---|---|---|
| `push_sent` | Bildirim baslangici | `notification_id`, `notification_type`, `target_id` |
| `push_received` | Teslimat | `notification_id`, `device_type` |
| `push_opened` | CTR | `notification_id`, `latency_ms` |
| `push_dismissed` | Negatif sinyal | `notification_id` |
| `notification_settings_changed` | Fatigue/opt-out | `key`, `old_value`, `new_value` |
| `crash_reported` | Stabilite | `screen`, `error_hash`, `app_version` |
| `slow_screen` | Performans | `screen`, `load_ms` |
| `feature_flag_assigned` | A/B test | `flag_key`, `variant` |

### Bu faz ne acar?

- Kisi bazli en iyi push saati
- Bildirim tipi bazli CTR
- Notification fatigue tespiti
- Crash ve yavas ekranlarin engagement'a etkisi
- A/B test altyapisi

---

## Faz 7: Moderasyon ve Guvenlik

Topluluk kalitesi ve guvenlik icin eklenir.

### Event'ler

| Event | Amac | Kritik Payload |
|---|---|---|
| `report_filed` | Kullanici raporu | `target_type`, `target_id`, `reason_key` |
| `mod_action_taken` | Moderator aksiyonu | `target_type`, `target_id`, `action`, `reason_key` |
| `content_removed` | Icerik temizligi | `post_id`, `reason_key` |
| `user_warned` | Kullanici uyarisi | `target_user_hash`, `warning_type` |
| `appeal_filed` | Itiraz sureci | `action_id` |
| `automod_triggered` | Otomatik moderasyon | `post_id`, `rule_key`, `confidence_bucket` |

### Bu faz ne acar?

- Hangi kanallarda moderasyon riski yuksek?
- Rapor -> aksiyon suresi
- Serial reporter / problemli pattern tespiti
- Auto-mod dogruluk analizi

---

## Onerilen Uygulama Sirasi

### Sprint 1: MVP Telemetri

Eklenir:

- `app_session_started`
- `app_session_ended`
- `channel_session_started`
- `channel_session_ended`
- `post_impression`
- `reaction_added`
- `reaction_removed`
- `voice_session_started`
- `voice_session_ended`

Basari kriteri:

- Kullanici bazli aktif dakika hesaplanabiliyor.
- Kanal bazli ortalama session suresi hesaplanabiliyor.
- Post bazli impression -> reaction donusumu hesaplanabiliyor.
- Voice co-presence matrix cikabiliyor.

### Sprint 2: Feed Feedback

Eklenir:

- `feed_loaded`
- `feed_scroll`
- `post_saved`
- `post_shared`
- `post_hidden`
- `link_clicked`
- `media_opened`

Basari kriteri:

- Feed model versiyonlari karsilastirilabiliyor.
- Post kalite skoru sadece reaction'a bagli kalmiyor.
- Negatif feedback feed modeline girebiliyor.

### Sprint 3: Sosyal Graph

Eklenir:

- `profile_viewed`
- `mention_clicked`
- `dm_opened`
- `dm_sent_meta`
- `user_followed`
- `user_muted`

Basari kriteri:

- Kisi yakinlik skoru hesaplanabiliyor.
- Yakin cevre postlari feed'de ayrica agirliklandirilabiliyor.
- Yeni arkadas/oda onerisi icin graph feature'lari olusuyor.

### Sprint 4: Etkinlik Funnel

Eklenir:

- `event_viewed`
- `event_interested`
- `event_joined`
- `event_left`
- `event_reminder_set`
- `event_shared`
- `event_check_in`

Basari kriteri:

- Etkinlik view -> join -> check-in funnel'i gorulebiliyor.
- No-show ve ilgi kaybi analiz edilebiliyor.
- Kisiye ozel etkinlik onerisi icin feature set olusuyor.

### Sprint 5: Search, Onboarding, Notifications

Eklenir:

- `search_query_submitted`
- `search_result_clicked`
- `search_no_result`
- `onboarding_step_completed`
- `interest_selected`
- `push_opened`
- `notification_settings_changed`

Basari kriteri:

- Cold start feed daha iyi basliyor.
- Kullanici arayip bulamadigi konular raporlanabiliyor.
- Bildirimlerin retention etkisi olculebiliyor.

---

## Ilk Dashboard'lar

MVP bittiginde kurulabilecek ilk dashboard'lar:

1. **User Engagement Dashboard**
   - DAU/WAU
   - Ortalama session suresi
   - Kullanici basina aktif dakika
   - Aktif saat heatmap'i

2. **Channel Health Dashboard**
   - Kanal bazli session suresi
   - Post gorulme/reaction/comment donusumu
   - Lurker/creator orani
   - En yapiskan kanallar

3. **Feed Quality Dashboard**
   - Impression -> dwell -> reaction funnel
   - Rank bazli dwell
   - Feed yuzeyi bazli CTR/reaction
   - Model versiyonu bazli performans

4. **Voice Social Graph Dashboard**
   - Sesli kanal toplam dakika
   - Kullanici basina voice dakika
   - Co-presence pair'leri
   - Dinleyici/konusmaci segmentleri

---

## En Kritik Kararlar

1. `post_impression` hacimli olacak; client-side batching ve sampling plani bastan yapilmali.
2. `voice_session_ended.peers_overlap` sosyal graph icin cok degerli ama privacy olarak hassas; opt-out ve hash sart.
3. Reaction aggregate yeterli degil; `reaction_added` actor-level tutulmali.
4. Feed modelini ileride gelistirmek icin `surface`, `rank`, `model_version`, `request_id` gibi alanlar ilk gunden eklenmeli.
5. DM ve voice icerigi toplanmamali; sadece davranis metadata'si yeterli.

---

## Kisa Ozet

MVP icin asagidaki event seti yeterli:

- `app_session_started`
- `app_session_ended`
- `channel_session_started`
- `channel_session_ended`
- `post_impression`
- `reaction_added`
- `reaction_removed`
- `voice_session_started`
- `voice_session_ended`

Bu set ile ilk defa su sorular cevaplanabilir:

- Kullanici hangi kanalda kac dakika gecirdi?
- Hangi postlari gordu ama tepki vermedi?
- Hangi postlar gercekten okundu?
- Hangi kisiler sesli odalarda birlikte vakit geciriyor?
- Feed siralamasi hangi pozisyonda ise yariyor?
- Kullanici bazli ilgi ve yakinlik sinyalleri nasil olusuyor?

Sonraki fazlarda feed feedback, sosyal graph, etkinlik funnel, search/onboarding, bildirim ve moderasyon event'leri eklenerek analytics sistemi adim adim buyutulmeli.
