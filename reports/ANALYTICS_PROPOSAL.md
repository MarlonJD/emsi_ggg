# EMSI Analytics Veri Toplama Önerisi

> Mevcut vault sadece **post + tepki** verisini içeriyor. Bu, "ne yazıldı" ve "ne kadar tepki aldı" sorularını cevaplayabiliyor. Asıl güç, **kullanıcı davranışını ölçen telemetri** eklenince ortaya çıkar: kim nerede ne kadar kalıyor, kiminle birlikteyken yazıyor, hangi içeriği gerçekten okuyor vs.
>
> Bu doküman: (1) toplanması önerilen 14 kategori veri, (2) her birinin açacağı yeni analiz/feed yetenekleri, (3) örnek event schema'ları, (4) gizlilik ve faz önerileri.

---

## TL;DR — Önceliklendirilmiş Top 10

Bunları topladığın anda hem feed, hem öneri, hem kullanıcı analizi bambaşka bir lige çıkar:

| # | Event | Neyi Açar |
|---|---|---|
| 1 | `post_impression` (post görüldü + dwell süresi) | Feed kişiselleştirme, gerçek "okundu" sinyali |
| 2 | `channel_session` (kanala girip çıkma + süre) | Kanal yapışkanlığı, "ev kanalı" tespiti |
| 3 | `voice_session` (sesli odada bulunma + birliktelik) | Sosyal graf, "kankalık" skoru |
| 4 | `reaction_added` / `reaction_removed` (zamanlı) | Sentiment timeline, hızlı tepki ölçümü |
| 5 | `notification_opened` / `dismissed` | Bildirim stratejisi optimizasyonu |
| 6 | `profile_view` (kim kime baktı) | Sosyal merak grafı |
| 7 | `event_intent` (ilgileniyor / katılacağım) | Etkinlik tahmini, kişisel öneri |
| 8 | `dm_sent` metadata (sadece sayım, içerik değil) | Yakın arkadaş tespiti |
| 9 | `scroll_depth` (feed'de ne kadar aşağı indi) | Feed kalitesi ölçümü |
| 10 | `search_query` (anonim) | Boşluk analizi, FAQ üretimi |

---

## 1. Engagement / Süre Bazlı Veri

### Toplanacak event'ler

| Event | Payload (örnek) |
|---|---|
| `session_start` | `{user_id, device, app_version, network_type, started_at}` |
| `session_end` | `{user_id, duration_sec, screens_visited, ended_at}` |
| `channel_session` | `{user_id, channel_id, entered_at, left_at, scroll_depth, posts_seen}` |
| `voice_session` | `{user_id, voice_channel_id, entered_at, left_at, peers_present:[user_id,...], spoke_for_sec, was_muted_sec, camera_on_sec}` |
| `post_impression` | `{user_id, post_id, channel_id, shown_at, dwell_ms, was_visible_pct}` |
| `dm_view_session` | `{user_id, conversation_id, entered_at, left_at}` |
| `background_to_foreground` | `{user_id, background_duration_sec}` |

### Açacağı analizler

- **Gerçek "okudu" sinyali** — emoji atmadığı halde uzun süre dwell ettiği postlar
- **"Ev kanalı" tespiti** — bir kullanıcının %X+ vaktini geçirdiği 1-2 kanal
- **Yapışkanlık eğrileri** — kanal × ortalama session süresi
- **Pasif vs aktif kullanıcılar** — "lurker" oranı (okuyor ama yazmıyor)
- **Voice co-presence matrix** — kim kiminle aynı sesli odada zaman geçirdi
- **"Kankalık skoru"** — `birlikte_geçirilen_dk × frekans / max`
- **Voice user clusters** — sesli odalarda oluşan doğal grup tespiti
- **Konuşma vs dinleme oranı** — bazıları sürekli konuşur, bazıları dinler

### Feed yeteneği

- "Bu kullanıcı genelde 20:00-22:00 arası 15 dk aktif" → tam o saatte highlight gönder
- "Bu post'u 3 sn'den az gördüğü için tekrar göster"
- "Sesli odada birlikte vakit geçirdiği X'in yeni post'unu öncelik ver"

---

## 2. İçerik Etkileşimi (Mikro Aksiyonlar)

### Toplanacak event'ler

| Event | Payload |
|---|---|
| `reaction_added` | `{user_id, post_id, emoji_key, reacted_at, time_since_post_sec}` |
| `reaction_removed` | `{user_id, post_id, emoji_key, removed_at}` |
| `post_long_press` | `{user_id, post_id, action: "react/quote/copy/save"}` |
| `post_saved` | `{user_id, post_id, saved_at}` |
| `post_shared` | `{user_id, post_id, share_destination}` |
| `post_hidden` | `{user_id, post_id, reason}` |
| `post_reported` | `{user_id, post_id, reason_key}` |
| `link_clicked` | `{user_id, post_id, url_domain}` |
| `image_zoomed` | `{user_id, post_id, image_idx}` |
| `video_play` | `{user_id, post_id, duration_watched_ms, completed:bool}` |
| `audio_play` | `{user_id, post_id, duration_ms}` |
| `translate_clicked` | `{user_id, post_id, source_lang}` |
| `quote_post` | `{user_id, source_post_id, new_post_id}` |

### Açacağı analizler

- **Tepki hızı dağılımı** — kullanıcının ortalama "kaç sn'de tepki veriyor" profili
- **Tepki sadakati** — aynı kullanıcı aynı emoji'yi tekrar tekrar mı kullanıyor (signature emoji)
- **Save oranı yüksek postlar** — "değerli içerik" sinyali (viral ≠ değerli)
- **Hide / report sinyalleri** → otomatik moderasyon
- **Video tamamlanma oranı** → kaliteli vs clickbait video tespiti
- **Aynı kullanıcının "saved" listesinin ortak kelime profili** → kişisel ilgi alanı
- **"Saatte kaç emoji atıyor" rate** → bot tespiti

### Feed yeteneği

- "X kullanıcısı `blue_heart` emojisi ile en hızlı tepki veriyor → bu emojiye benzer hızlı tepki ihtimali yüksek postları öncelik ver"
- "Video tamamlama oranı yüksek olduğunda altyazılı versiyon öner"
- "Save edilmiş post'ların ortalama uzunluğu 200+ karakter → uzun düşünce yazıları feed üst sıralarda"

---

## 3. Sesli Kanal (Voice) Telemetrisi

### Toplanacak event'ler

| Event | Payload |
|---|---|
| `voice_join` | `{user_id, voice_channel_id, joined_at, current_peers:[...]}` |
| `voice_leave` | `{user_id, voice_channel_id, left_at, session_duration_sec}` |
| `voice_mute_toggle` | `{user_id, voice_channel_id, was_muted_at, was_unmuted_at}` |
| `voice_camera_toggle` | `{user_id, on_at / off_at}` |
| `voice_screenshare` | `{user_id, started_at, ended_at}` |
| `voice_speaking` | `{user_id, voice_channel_id, total_ms_speaking, total_ms_silent}` (periyodik aggregate) |
| `voice_peer_pair` | `{voice_channel_id, user_a, user_b, overlap_ms}` (her oturum sonu) |
| `voice_room_purpose_inferred` | `{voice_channel_id, top_words_in_text_companion, inferred_purpose}` |

### Açacağı analizler

- **Voice co-presence graph** — "X ile Y aynı odada toplam 47 saat geçirmiş"
- **Voice "neighborhood" tespiti** — düzenli aynı insanlarla çıkanlar = doğal grup
- **Sessiz dinleyiciler** — `silent_ms / total_ms > 0.8` ama her gün giriyor (chill / co-working tipi)
- **Konuşmacı tipleri** — speaking_time dağılımı (alpha, balanced, listener)
- **Voice room kategorizasyonu** — ses + chat birleşince odanın "tipi" çıkarılabilir (müzik/oyun/sohbet/çalışma)
- **Voice → text dönüşümü** — sesli odadan çıktıktan sonra metinde ne yazıyor?
- **Camera kullanım oranı** — yakın grup vs uzak grup (kamera açıklığı = samimiyet sinyali)
- **Anomali**: birden anormal sessizleşen kullanıcı (kaybolma sinyali)

### Feed yeteneği

- "Bu sabah Y ile aynı odadaydın, Y'nin yeni post'unu öncelik ver"
- "Senin co-presence grafında en yakın 5 kişinin postları senin için kürate edildi"
- "Çalışma odasındaki insanların paylaştığı kaynaklar feed'inde"

---

## 4. Sosyal Graf / İlişki Sinyalleri

### Toplanacak event'ler

| Event | Payload |
|---|---|
| `dm_sent_meta` | `{user_id_from, user_id_to_or_group_id, message_length, sent_at}` (içerik DEĞİL) |
| `dm_opened` | `{user_id, conversation_id, opened_at}` |
| `profile_viewed` | `{viewer_id, viewed_id, viewed_at, came_from_screen}` |
| `friend_followed` | `{user_id, target_user_id, followed_at}` |
| `friend_unfollowed` | `{user_id, target_user_id, unfollowed_at}` |
| `user_muted` | `{user_id, muted_user_id}` |
| `user_blocked` | `{user_id, blocked_user_id}` |
| `mention_clicked` | `{viewer_id, mentioned_user_id, post_id}` |

### Açacağı analizler

- **"Yakın arkadaş" skoru** — DM frequency + voice co-presence + mutual mention + profile views
- **Tek yönlü vs karşılıklı ilişkiler** — A → B çok yazıyor ama B → A yazmıyor (parasocial)
- **"Stalking" sinyali** — profile view çok, mutual etkileşim yok
- **Cluster detection** — yoğun DM eden gruplar = kapalı grup
- **Bridge users** — birden fazla cluster arasında köprü kuran
- **Yeni arkadaşlık ihtimalleri** — "X ile aynı 5 odadaydın, hiç DM atmadın → arkadaş öner"
- **Sosyal sermaye** — kişinin etrafındaki "network density"
- **Kaybolan ilişkiler** — eskiden DM atan, son 30 gündür yazmayan çiftler

### Feed yeteneği

- "Yakın arkadaş tier"ı için ayrı feed kategorisi
- DM activity bazlı "Story" benzeri öne çıkarma
- "Senin gibi düşünenler" — aynı kişilere reaksiyon veren benzer profiller

---

## 5. Etkinlik / Event Funnel

### Toplanacak event'ler

| Event | Payload |
|---|---|
| `event_viewed` | `{user_id, event_id, viewed_at, came_from}` |
| `event_interested` | `{user_id, event_id, marked_at}` |
| `event_uninterested` | `{user_id, event_id}` |
| `event_intent_to_attend` | `{user_id, event_id, intent_at}` |
| `event_ticket_purchased` | `{user_id, event_id, ticket_type, paid_at}` |
| `event_ticket_canceled` | `{user_id, event_id, canceled_at, reason}` |
| `event_reminder_set` | `{user_id, event_id, remind_at}` |
| `event_friend_invited` | `{user_id, invited_user_id, event_id}` |
| `event_check_in` | `{user_id, event_id, checked_in_at, location_proof}` (varsa) |
| `event_share` | `{user_id, event_id, share_destination}` |
| `event_chat_participated` | `{user_id, event_chat_channel_id, message_count}` |

### Açacağı analizler

- **Funnel oranı per event** — view → interested → ticket → check-in dropoff
- **No-show rate** — bilet alıp gelmeyen
- **"Birlikte gitti" graph** — etkinliklerde co-attendance ilişki haritası
- **Kişisel etkinlik tipi tercihi** — bu kullanıcı parti mi spor mu seviyor
- **Mood × event correlation** — bir etkinlik sonrası kişinin postları nasıl?
- **Repeat attender ranking** — markaya bağımlı kullanıcılar
- **Pre-event hype score** — paylaşım/mention/intent toplam = tahmini katılım
- **Bilet iade pattern'i** — hangi format daha çok iptal ediyor?

### Feed yeteneği

- "Birlikte gittiğin Z, yeni etkinliğe ilgili gösterdi"
- "İlgilendiğin etkinlik için hâlâ bilet kalmamış"
- "Geçen ay 3 farklı stand-up etkinliğine gittin, bu hafta benzer 2 etkinlik var"

---

## 6. Feed / Keşif Davranışı

### Toplanacak event'ler

| Event | Payload |
|---|---|
| `feed_impression` | `{user_id, feed_type:"home/channel/explore", posts_loaded, posts_visible_at_least_50pct:[post_id,...]}` |
| `feed_scroll` | `{user_id, scroll_depth, max_post_idx_reached, time_to_scroll_ms}` |
| `feed_refresh` | `{user_id, feed_type, refresh_at, new_posts_count}` |
| `feed_empty_state` | `{user_id, feed_type, reason}` |
| `recommendation_shown` | `{user_id, rec_type, item_id, rank, model_version}` |
| `recommendation_accepted` | `{user_id, rec_type, item_id, action}` |
| `recommendation_dismissed` | `{user_id, rec_type, item_id}` |
| `for_you_vs_following_switch` | `{user_id, switched_to}` |
| `filter_applied` | `{user_id, filter_key, filter_value}` |
| `tab_switched` | `{user_id, from_tab, to_tab}` |

### Açacağı analizler

- **Scroll-to-react rasyo** — kaç post görüldü, kaçına tepki verildi (feed kalitesi)
- **Bounce rate per feed type** — Home vs Channel vs Explore
- **Recommendation acceptance rate** — model A vs model B
- **Refresh frenzy** — sürekli refresh atan kullanıcılar (FOMO sinyali)
- **Sessions per day distribution** — yapışkanlık
- **Channel discovery rate** — yeni kanal bulma oranı
- **Filter usage** — hangi filtreler kullanılıyor (UX kararı)

### Feed yeteneği

- Reinforcement learning ile feed ranking optimize
- A/B test infrastructure her tavsiye için
- "İlgini çekmeyen post" — gizleyip benzerlerini azalt

---

## 7. Arama / Discovery

### Toplanacak event'ler

| Event | Payload |
|---|---|
| `search_started` | `{user_id, started_at}` |
| `search_query` | `{user_id, query_normalized, query_length, started_typing_at, submitted_at}` |
| `search_result_clicked` | `{user_id, query, result_type, result_id, result_position}` |
| `search_no_result` | `{user_id, query}` |
| `search_abandoned` | `{user_id, query, ms_spent}` |
| `search_suggestion_accepted` | `{user_id, suggested_query, original_query}` |
| `recent_search_cleared` | `{user_id}` |

### Açacağı analizler

- **"No result" sözlüğü** — kullanıcı arıyor ama bulamıyor → içerik / etiket boşlukları
- **Top 100 sorgular** → FAQ adayları
- **Sorgu uzunluğu dağılımı** — uzun vs kısa
- **Click-through rate per result type** — kullanıcı en çok hangi tip sonucu açıyor?
- **Trend sorgular** — son 7 gün vs son 30 gün
- **Yazma → submit hızı** — şüphe yoğunluğu

---

## 8. Bildirim Mühendisliği

### Toplanacak event'ler

| Event | Payload |
|---|---|
| `push_sent` | `{user_id, notification_type, post_id_or_event_id, sent_at}` |
| `push_received` | `{user_id, notification_id, received_at, device}` |
| `push_opened` | `{user_id, notification_id, opened_at, latency_ms}` |
| `push_dismissed` | `{user_id, notification_id}` |
| `in_app_notification_seen` | `{user_id, notif_id, seen_at}` |
| `in_app_notification_tapped` | `{user_id, notif_id}` |
| `notification_settings_changed` | `{user_id, key, old_value, new_value}` |
| `dnd_mode_toggle` | `{user_id, enabled_at, disabled_at}` |

### Açacağı analizler

- **Push CTR per type** — DM, mention, event, reaction... hangi tip en çok açılıyor?
- **Optimal push saati per user** — geçmiş open-rate'ten kişisel optimal zaman
- **Notification fatigue** — son 7 günde X push aldı, hiçbirini açmadı → susturma sinyali
- **Latency** — push received → opened süresi (acil mi pasif mi?)
- **Opt-out rate per type** — hangi bildirim tipi sinir bozucu?

---

## 9. Profil / Onboarding Sinyalleri

### Toplanacak event'ler

| Event | Payload |
|---|---|
| `onboarding_step_completed` | `{user_id, step_key, completed_at, time_spent_sec}` |
| `onboarding_step_skipped` | `{user_id, step_key}` |
| `profile_field_updated` | `{user_id, field_key, was_empty_before:bool, updated_at}` |
| `avatar_uploaded` | `{user_id, source: "camera/gallery"}` |
| `bio_updated` | `{user_id, new_length}` |
| `interest_selected` | `{user_id, interest_tags:[...]}` |
| `theme_changed` | `{user_id, theme_key}` |

### Açacağı analizler

- **Onboarding funnel** — hangi adımda kaybediyoruz
- **Cold start çözümü** — interest_tags ile günlük 0 feed problemi
- **Profile completeness × retention** korelasyonu
- **Avatar var/yok × engagement farkı**

---

## 10. Konum / Bağlam

### Toplanacak event'ler

| Event | Payload |
|---|---|
| `location_inferred` | `{user_id, city_hash, lat_round, lng_round, inferred_at}` (rounded, k-anonymity) |
| `location_changed` | `{user_id, from_city, to_city}` |
| `event_check_in_geo` | `{user_id, event_id, distance_to_venue_m}` |
| `app_open_context` | `{user_id, on_wifi:bool, weekday, hour_bucket}` |

### Açacağı analizler

- **Şehir doğrulama** — kanal adı yerine gerçek lokasyon (vault'ta şu an kanal adı tahmini var)
- **Şehir geçişleri** — Ankara'dan İstanbul'a taşınanlar
- **Event venue uzaklık** — herkes ne kadar uzaktan geliyor?
- **Wifi vs mobil veri** — video oynatma kararı

---

## 11. Cihaz / Teknik

### Toplanacak event'ler

| Event | Payload |
|---|---|
| `app_launched` | `{user_id, app_version, os, device_model, locale}` |
| `crash_reported` | `{user_id, version, screen, error_hash}` |
| `slow_screen` | `{user_id, screen, load_ms}` |
| `feature_flag_assignment` | `{user_id, flag_key, variant}` |
| `network_change` | `{user_id, from, to}` |
| `offline_duration` | `{user_id, offline_started_at, restored_at}` |

### Açacağı analizler

- **Crash hotspot screen'ler** — şu kanalda %3 crash, üründe kritik
- **Versiyon dağılımı** — eski sürüm kullanıcı oranı
- **Slow screen impact** — yavaş ekran × churn riski
- **Feature flag etki** — A/B test analizi

---

## 12. Mod / Wellbeing (Opsiyonel & Onaylı)

### Toplanacak event'ler

| Event | Payload |
|---|---|
| `mood_checkin` | `{user_id, mood:"happy/neutral/sad", optional_note, recorded_at}` |
| `weekly_pulse` | `{user_id, scores:{community, friends, content}, week}` |
| `nps_response` | `{user_id, score:0-10, comment}` |
| `feature_satisfaction` | `{user_id, feature_key, score:1-5}` |
| `take_a_break_suggested` | `{user_id, suggested_at, reason}` |
| `take_a_break_accepted` | `{user_id}` |

### Açacağı analizler

- **Mood × app metrics korelasyonu** — engagement düştükçe mood düşüyor mu?
- **NPS detractor analizi** — düşük puan verenlerin son hafta davranışı
- **Wellbeing dashboard** — topluluk ruh hali takibi
- **"Çok kaldın" uyarı** — sağlıklı kullanım nudging

---

## 13. Moderasyon Sinyalleri

### Toplanacak event'ler

| Event | Payload |
|---|---|
| `report_filed` | `{reporter_id, target_post_id, reason_key, filed_at}` |
| `mod_action_taken` | `{moderator_id, target_id, action, taken_at}` |
| `user_warned` | `{user_id, warning_type}` |
| `content_removed` | `{post_id, reason, removed_at}` |
| `appeal_filed` | `{user_id, original_action_id}` |
| `automod_triggered` | `{post_id, rule_key, action}` |

### Açacağı analizler

- **Report concentration** — hangi user'lar serial reporter
- **Mod response time** — şikayet → aksiyon süresi
- **Auto-mod accuracy** — automod tetiklendi, mod sonradan geri aldı oranı
- **Reputation score per user** — geçmiş ihlal/uyarı/temizlik

---

## 14. Monetization (Bilet / Premium)

### Toplanacak event'ler

| Event | Payload |
|---|---|
| `purchase_started` | `{user_id, sku, started_at}` |
| `purchase_completed` | `{user_id, sku, amount, currency, completed_at}` |
| `purchase_failed` | `{user_id, sku, error_code}` |
| `refund_requested` | `{user_id, sku, reason}` |
| `promo_code_used` | `{user_id, code, sku}` |
| `payment_method_added` | `{user_id, type}` |
| `payment_method_failed` | `{user_id, type, error}` |

### Açacağı analizler

- **LTV per cohort**
- **Conversion funnel** — interest → purchase
- **Refund pattern** — hangi format çok iade
- **Payment failure analizi**

---

## Açılacak YENİ ANALİZ / FEATURE Listesi

Yukarıdaki veriler birleştiğinde mevcut sistemde olmayan şunlar mümkün hale gelir:

### A) Kişiselleştirme

1. **Personalized "For You" feed** — collaborative filtering tabanlı ranking
2. **"Best time to post" önerisi** — kullanıcının takipçileri en çok ne zaman online
3. **Otomatik bildirim zamanı** — kişi başına optimal saat
4. **Smart channel recommendations** — "senin gibi X kullanıcılar şu kanalları seviyor"
5. **Friend suggestions (Voice co-presence + DM + mention bazlı)**
6. **Saved'lerine göre konu önerisi**

### B) Sosyal Graf

7. **"Yakın arkadaş" tier'ı** — engagement bazlı close-friend listesi
8. **Cluster detection** — topluluk içi alt gruplar
9. **Bridge user keşfi** — gruplar arası köprü
10. **"Birlikte gittiğin" etkinlik listesi otomatik
11. **Voice neighborhood map** — kim kiminle hangi odada vakit geçiriyor

### C) Kullanıcı Refahı / Retention

12. **Churn risk score** — günlük güncellenen
13. **"Take a break" gentle nudging**
14. **Comeback campaign** — 14 gün aktif olmayanlar için kişiselleştirilmiş içerik
15. **Toxic ortam tespiti** — bir kullanıcı sürekli negatif tepki alıyorsa erken uyarı

### D) Ürün Geliştirme

16. **A/B test infrastructure** — feature flag + event correlation
17. **Crash → screen × version isi haritası
18. **No-result search dictionary** → içerik / etiket boşlukları
19. **Slow screen pinpoint**
20. **Onboarding funnel optimization**

### E) Topluluk / Moderasyon

21. **Real-time topic trending** — son 1 saatte patlayan kelimeler
22. **Auto-mod akıllı eşik** — kullanıcı reputation ile ağırlıklandırılmış
23. **Event ROI dashboard** — pre/post mood + attendance + ticket sales
24. **Anomali alarm sistemi** (sentiment dipleri, şikayet pikleri)

### F) "Personal Wrap" / Spotify Wrapped tarzı

25. **Yıl sonu kişisel rapor**:
    - Bu yıl X postu yazdın, Y tepki aldın
    - Top 5 arkadaşın
    - En çok geçirdiğin oda
    - En sevdiğin emoji
    - En aktif olduğun ay
    - En çok katıldığın etkinlik tipi
    - "Senin gibi olan" 3 kişi
    - Yıllık mutluluk skorun
    - "En viral postun"
    - "Sesli odada toplam X saat geçirdin"
    - Kişisel takvim haritası

---

## Önerilen Event Schema (Generic)

Tüm event'ler bu base şemayı paylaşmalı:

```json
{
  "event_id": "uuid",
  "event_name": "channel_session",
  "event_version": 1,
  "user_id": "hashed_user_id",
  "session_id": "uuid",
  "occurred_at": "ISO8601",
  "received_at": "ISO8601",
  "client": {
    "platform": "ios/android/web",
    "app_version": "1.2.3",
    "os_version": "iOS 18.4",
    "device_model": "iPhone15,2",
    "locale": "tr-TR",
    "timezone": "Europe/Istanbul"
  },
  "context": {
    "screen": "channel_feed",
    "previous_screen": "home_feed",
    "ab_variants": {"feed_rank_v2": "treatment"}
  },
  "payload": {
    "channel_id": 123,
    "entered_at": "...",
    "left_at": "...",
    "duration_sec": 245,
    "posts_seen": 47,
    "scroll_depth_pct": 78
  }
}
```

Backend'de bu event'ler:

1. Kinesis / Kafka / Pub-Sub gibi bir stream'e gider
2. Real-time için Redis / ClickHouse'a flush
3. Uzun vadeli için S3 + Parquet → BigQuery / Snowflake / DuckDB
4. ML modeller için günlük feature store snapshot
5. Vault'a günlük aggregate snapshot

---

## Faz Önerisi (3 sprint planı)

### Sprint 1 — Temel telemetri (2 hafta)

Toplanacak ilk dalga:

- `session_start/end`
- `channel_session`
- `post_impression`
- `reaction_added/removed` (zamanlı)
- `notification_opened/dismissed`
- `app_launched`
- `crash_reported`

Çıktı: Mevcut "post + tepki" verisinin altına **dwell + bildirim engagement** katmanı.

### Sprint 2 — Sosyal sinyaller (2 hafta)

- `voice_session` + `voice_peer_pair`
- `profile_view`
- `dm_sent_meta` (sayım only, içerik değil)
- `mention_clicked`
- `event_intent_to_attend`

Çıktı: Co-presence graph + close-friend tier inşa edilebilir.

### Sprint 3 — Öneri & feed (2 hafta)

- `feed_impression` + `scroll_depth`
- `recommendation_shown/accepted/dismissed`
- `search_query`
- `for_you_vs_following_switch`
- `filter_applied`

Çıktı: A/B test edilebilir feed ranking + personalized feed v1.

### Sprint 4+ (devamı)

- Wellbeing / mood check-in
- Monetization tracking
- Premium moderasyon sinyalleri

---

## Gizlilik & Etik Notları

1. **Açık consent** — kullanıcıya hangi verilerin toplandığı şeffaf gösterilmeli (granular toggle)
2. **DM içeriği TOPLANMAZ** — sadece metadata (length, timestamp, partner_hash)
3. **PII separation** — analytics event'ler `user_id` yerine `user_hash` taşımalı; PII map ayrı vault
4. **k-anonymity** — şehir, doğum tarihi vb. attribute'lar gruplandırıldıktan sonra raporlanmalı (min N = 5)
5. **Retention policy** — ham event'ler 90-180 gün, sonrası aggregate
6. **Right to delete** — kullanıcı silinince event'ler de geri çekilebilmeli (GDPR/KVKK)
7. **Local-only opsiyon** — bazı sinyaller cihazda kalsın, sadece feature flag açıkken merkeze gitsin
8. **Opt-out granular** — "feed personalization tamam, mood tracking hayır" diyebilmeli
9. **"Data export" hakkı** — kullanıcı kendi verisini indirebilmeli
10. **Çocuk koruma** — yaş < 18 kullanıcılar için reduced telemetry

---

## "Personal Wrap" Demosu için Minimum Veri Seti

Kullanıcının kendi yıllık raporunu sevip paylaşabilmesi için en az bunlar lazım:

| Veri | Hesaplama |
|---|---|
| Toplam post | mevcut |
| Toplam tepki alınan | mevcut |
| Toplam kanal | mevcut |
| **Toplam aktif saat** | `session_start/end` lazım |
| **Top 3 ev kanalı** | `channel_session.duration` |
| **Top 5 arkadaş** | `voice_session.peers` + `dm_sent_meta` + `mention` toplamı |
| **Top emoji** | mevcut (reaction_added) |
| **Top etkinlik** | `event_intent_to_attend` + `event_check_in` |
| **Mutluluk skoru** | mevcut (reaction sentiment) |
| **Yıllık aktif ay haritası** | mevcut + session verisi ile daha doğru |
| **"Senin gibi olan" 3 kişi** | collaborative filtering |
| **"Hatırlatma" — en viral postun** | mevcut |
| **Toplam sesli oda saati** | `voice_session.duration_sec` |
| **Saatlere göre profil** | `session_start.hour` dağılımı |

Yani sadece **3 yeni event** (`session_start`, `channel_session`, `voice_session`) eklersen "Spotify Wrapped" benzeri yıl sonu raporu çıkar.

---

## Kapanış

Mevcut vault zaten zengin — **ne yazıldı, ne tepki aldı, kim mention etti**'yi biliyorsun. Ama hâlâ **kim ne kadar zaman geçirdi, kim kimle vakit geçirdi, kim ne gördü ama tepki vermedi** soruları cevapsız.

Yukarıdaki 14 kategorinin **en azından ilk 5'ini** (engagement süre + içerik etkileşimi + voice + sosyal graf + event funnel) topladığın anda:

- **Feed kişiselleştirilebilir**
- **Arkadaş önerisi çıkar**
- **Çürüme (churn) öngörülebilir**
- **Bildirim akıllılaşır**
- **Yıl sonu "Personal Wrap" üretilebilir**
- **Etkinlik ROI'si net ölçülebilir**

Üst düzey strateji: önce **non-PII, aggregate, opt-out edilebilir telemetri** ile başla; sonra kullanıcının **opt-in** verdiği özelliklerle derinleştir.
