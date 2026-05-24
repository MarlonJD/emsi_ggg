# EMSI Personalized Feed Roadmap

Bu dokuman, analytics event'leri toplandiktan sonra kullanicilara nasil kisilestirilmis feed sunulabilecegini anlatir.

Hedef: Her kullanici icin daha alakali, daha sosyal, daha canli ve daha saglikli bir feed uretmek.

Ana fikir:

- Ham event'ler feed'e direkt sokulmaz.
- Event'lerden kisi, kanal, post, yazar ve sosyal yakinlik feature'lari uretilir.
- Feed once aday postlari toplar.
- Sonra her aday post icin kisiye ozel skor hesaplar.
- En sonda cesitlilik, guvenlik, tazelik ve kesif kurallari uygulanir.

---

## Feed Hedefleri

Kisilesmis feed'in optimize edecegi sey tek basina "reaction" olmamali. EMSI gibi topluluk uygulamasinda iyi feed su dengeyi kurmali:

1. **Ilgi**: Kullanici gercekten okumak, tepki vermek veya yorum yapmak istiyor mu?
2. **Sosyal yakinlik**: Kullanicinin tanidigi veya beraber vakit gecirdigi kisilerin icerikleri gorunuyor mu?
3. **Kanal aliskanligi**: Kullanici en cok hangi odalarda zaman geciriyor?
4. **Kesif**: Kullanici yeni oda, yeni kisi ve yeni etkinlik kesfediyor mu?
5. **Tazelik**: Feed eski ve bayatlamis icerige takilip kalmiyor mu?
6. **Saglik**: Spam, drama, negatif veya rahatsiz edici icerikler sinirli kaliyor mu?
7. **Cesitlilik**: Feed tek kisiye, tek kanala veya tek konuya kilitlenmiyor mu?

---

## MVP Feed Yaklasimi

Ilk versiyonda ML sart degil. En dogru baslangic rule-based + agirlikli skor olur.

MVP hedefi:

- Mevcut post verisini kullanmak.
- Yeni analytics event'leri ile kisi bazli ilgi sinyali eklemek.
- Basit ve aciklanabilir skorla feed uretmek.
- Event verisi biriktikce learning-to-rank modele gecmek.

MVP icin gerekli event'ler:

- `app_session_started`
- `app_session_ended`
- `channel_session_started`
- `channel_session_ended`
- `post_impression`
- `reaction_added`
- `reaction_removed`
- `voice_session_started`
- `voice_session_ended`

Bu event'lerle ilk feed sunlari anlayabilir:

- Kullanici hangi kanallarda vakit geciriyor?
- Hangi postlari gordu ama tepki vermedi?
- Hangi postlari uzun okudu?
- Kimlerle sesli odada beraber zaman geciriyor?
- Hangi emoji ve icerik tiplerine pozitif tepki veriyor?

---

## Feed Pipeline

Feed sistemi 5 asamada calismali:

1. **Candidate generation**
2. **Feature lookup**
3. **Scoring / ranking**
4. **Re-ranking / guardrails**
5. **Logging / feedback loop**

Akis:

```text
Kullanici feed acar
  -> aday postlar toplanir
  -> adaylar icin feature'lar cekilir
  -> her post kisiye gore skorlanir
  -> cesitlilik ve guvenlik kurallari uygulanir
  -> feed gosterilir
  -> impression/dwell/reaction/hide event'leri geri toplanir
```

---

## 1. Candidate Generation

Candidate generation, kullaniciya gosterilebilecek post adaylarini toplar. Bu asamada cok hassas skor gerekmez; amac yeterince iyi ve cesitli aday havuzu olusturmaktir.

### Aday Kaynaklari

| Kaynak | Aciklama | MVP Payi |
|---|---|---|
| Top channels | Kullanicinin en cok vakit gecirdigi kanallardan yeni postlar | %35 |
| Social authors | Yakin oldugu kisilerin yeni postlari | %20 |
| Trending posts | Son donemde yuksek dwell/reaction alan postlar | %15 |
| Voice proximity | Sesli odada beraber vakit gecirdigi kisilerin postlari | %10 |
| Similar users | Benzer kullanicilarin ilgilendigi postlar | %10 |
| Exploration | Yeni kanal/kisi/konu denemeleri | %10 |

MVP'de aday sayisi:

- Feed request basina 300-500 aday yeterli.
- Son kullaniciya 20-50 post gosterilir.
- Pagination icin cursor bazli devam edilir.

### Candidate Rules

Ilk versiyon icin basit kurallar:

- Son 72 saat postlari one al.
- Kullanicinin mute/block ettigi kisileri cikart.
- Kullaniciya zaten gosterilmis ve dusuk dwell almis postlari azalt.
- Report/moderation riski olan postlari cikart veya dusuk skorla.
- Aynen gorulen postu kisa sure icinde tekrar gosterme.

---

## 2. Feature Lookup

Her aday post icin kisiye ozel ve genel feature'lar gerekir.

### User Features

| Feature | Kaynak | Aciklama |
|---|---|---|
| `user_active_minutes_7d` | `app_session_ended` | Son 7 gun aktif dakika |
| `user_active_hour_bucket` | `app_session_started` | En aktif oldugu saat araliklari |
| `user_top_channels_30d` | `channel_session_ended` | En cok zaman gecirdigi kanallar |
| `user_lurker_score` | `post_impression`, `reaction_added` | Okuyor ama az tepki veriyor mu? |
| `user_creator_score` | post/comment data | Ne kadar icerik uretiyor? |
| `user_reaction_affinity` | `reaction_added` | Hangi emoji/tipleri seviyor? |
| `user_voice_minutes_30d` | `voice_session_ended` | Sesli oda aliskanligi |

### User-Channel Features

| Feature | Kaynak | Aciklama |
|---|---|---|
| `channel_affinity_score` | `channel_session_ended` | Bu kanalla kullanici ilgisi |
| `channel_dwell_avg` | `post_impression` | Bu kanalda ortalama okuma suresi |
| `channel_reaction_rate` | `reaction_added` | Bu kanalda gorulen postlara tepki orani |
| `channel_comment_rate` | comment data | Bu kanalda yorum yazma egilimi |
| `channel_recency` | `channel_session_started` | Bu kanala en son ne zaman girdi? |

### User-Author Features

| Feature | Kaynak | Aciklama |
|---|---|---|
| `author_affinity_score` | reaction/comment/mention/voice | Kullanici-yazar yakinligi |
| `author_voice_overlap_sec_30d` | `voice_session_ended` | Son 30 gun sesli odada beraber sure |
| `author_reaction_rate` | `reaction_added` | Bu yazarin postlarina tepki verdi mi? |
| `author_comment_rate` | reply/comment data | Bu yazarla konusmaya giriyor mu? |
| `author_seen_recently` | `post_impression` | Bu yazarin postlari cok mu gosterildi? |

### Post Features

| Feature | Kaynak | Aciklama |
|---|---|---|
| `post_age_minutes` | post data | Post ne kadar yeni? |
| `post_quality_score` | impression/reaction/comment | Genel kalite skoru |
| `post_dwell_avg` | `post_impression` | Ortalama okuma suresi |
| `post_reaction_rate` | `post_impression`, `reaction_added` | Gorenlerin tepki verme orani |
| `post_reply_rate` | comment data | Sohbet baslatma gucu |
| `post_negative_rate` | hide/report | Negatif feedback orani |
| `post_media_type` | post data | Text/image/video/link |
| `post_channel_id` | post data | Kanal baglami |

### Social Graph Features

| Feature | Kaynak | Aciklama |
|---|---|---|
| `co_presence_score` | `voice_session_ended` | Iki kisi beraber ne kadar vakit gecirdi? |
| `mutual_reaction_score` | `reaction_added` | Birbirlerinin postlarina tepki veriyorlar mi? |
| `mention_score` | mentions/clicks | Birbirlerini mention ediyorlar mi? |
| `dm_meta_score` | `dm_sent_meta` | DM metadata ile yakinlik sinyali |

Not: `dm_meta_score` opsiyonel ve privacy hassasidir. DM icerigi asla feed modeline sokulmamali.

---

## 3. MVP Ranking Score

Ilk feed modeli basit, anlasilir ve debug edilebilir olmali.

Onerilen MVP skor:

```text
feed_score =
  0.25 * channel_affinity
+ 0.20 * author_affinity
+ 0.20 * predicted_interest
+ 0.15 * post_quality
+ 0.10 * freshness
+ 0.05 * social_proximity
+ 0.05 * exploration_boost
- negative_feedback_penalty
- repetition_penalty
```

### Skor Bilesenleri

#### `channel_affinity`

Kullanicinin ilgili kanalda gecirdigi sure, ziyaret sikligi, dwell ve reaction oranindan hesaplanir.

Ornek:

```text
channel_affinity =
  0.50 * normalized_channel_minutes_30d
+ 0.25 * channel_visit_frequency_30d
+ 0.15 * channel_reaction_rate_30d
+ 0.10 * channel_comment_rate_30d
```

#### `author_affinity`

Kullanicinin post yazariyla yakinligini olcer.

Ornek:

```text
author_affinity =
  0.35 * voice_overlap_score
+ 0.25 * reaction_to_author_score
+ 0.20 * comment_interaction_score
+ 0.10 * mention_interaction_score
+ 0.10 * profile_view_score
```

MVP'de `profile_view_score` yoksa 0 kabul edilebilir.

#### `predicted_interest`

Kullanicinin bu postu okuma/tepki verme ihtimalini tahmin eden basit heuristic.

Baslangic kaynaklari:

- Ayni kanalda onceki dwell suresi
- Benzer uzunlukta postlara dwell
- Benzer medya tiplerine tepki
- Kullanici emoji/reaction aliskanligi
- Kullanici aktif saatinde postun yayinlanmis olmasi

#### `post_quality`

Postun genel topluluk kalitesidir. Kisiye ozel degildir.

Ornek:

```text
post_quality =
  0.35 * post_dwell_avg_score
+ 0.25 * post_reaction_rate
+ 0.20 * post_reply_rate
+ 0.10 * post_share_or_save_rate
- 0.30 * post_hide_or_report_rate
```

#### `freshness`

Yeni postlari one cikarir ama eski kaliteli postlari tamamen oldurmez.

Ornek:

```text
freshness = exp(-post_age_hours / 24)
```

#### `social_proximity`

Yazarin kullaniciya sosyal yakinligidir. Sesli oda beraberligi burada cok degerlidir.

#### `exploration_boost`

Yeni kanal/kisi/konu kesfi icin kucuk bir boost.

Kurallar:

- Kullanici son 30 gunde hic girmedigi ama benzer kullanicilarin sevdigi kanal.
- Kullanicinin ana kanallarina yakin topic'te yeni kanal.
- Yakindaki sosyal graph'in aktif oldugu kanal.

---

## 4. Re-ranking ve Guardrail

Skor siralamasi tek basina yeterli degil. Son listede urun kalitesi icin guardrail gerekir.

### Cesitlilik Kurallari

- Arka arkaya ayni kanaldan en fazla 2 post.
- Ayni yazardan ilk 20 post icinde en fazla 2 post.
- Ilk 20 postta en az 4 farkli kanal.
- Ilk 20 postta en az 20% kesif/yenilik kontenjani.
- Cok uzun postlari arka arkaya dizme.

### Negatif Feedback Kurallari

- Kullanici bir postu gizlediyse benzer postlari azalt.
- Kullanici bir yazari mute/block ettiyse tamamen cikart.
- Report edilmis postlar moderation status netlesene kadar dusuk skor alsin.
- Repeated low dwell alan kanal/yazar kombinasyonu azaltilsin.

### Tazelik Kurallari

- Son 1 saatin kaliteli postlarina tazelik boost ver.
- Eski ama cok kaliteli postlar 24-72 saat arasi kontrollu gosterilebilir.
- Kullanici postu gorduyse ve dwell dusukse tekrar gostermekten kacin.

### Exploration Kurallari

Kesif kontenjani kontrollu olmali:

- Feed'in %10-15'i kesif olabilir.
- Kesif postlari tamamen random olmamali.
- Benzer kullanicilarin ilgilendigi kanal/kisi/topic'ten secilmeli.
- Kesif postlari negatif feedback alirsa hizli azaltilmali.

---

## 5. Logging ve Feedback Loop

Feed'in gelismesi icin her feed request'i olculmeli.

### Gosterim Event'leri

Feed request sonunda:

```json
{
  "event_name": "feed_loaded",
  "payload": {
    "feed_type": "for_you",
    "request_id": "uuid",
    "model_version": "rule_v1",
    "post_ids": [538503, 538473],
    "candidate_count": 420
  }
}
```

Post gosterildiginde:

```json
{
  "event_name": "post_impression",
  "payload": {
    "request_id": "uuid",
    "post_id": 538503,
    "rank": 7,
    "surface": "for_you",
    "visible_pct": 82,
    "dwell_ms": 4200
  }
}
```

Kullanici aksiyonlari:

- `reaction_added`
- `reaction_removed`
- `post_saved`
- `post_shared`
- `post_hidden`
- `post_reported`
- `reply_created`
- `profile_viewed`

Bu loglar olmadan feed modelinin iyi mi kotu mu oldugu anlasilamaz.

---

## Feed Versiyonlari

### Feed V0: Mevcut / Chronological

Basit siralama:

- Kanal veya home feed'de yeni postlar
- Reaction aggregate ile populer postlar

Eksik:

- Kisi neyi seviyor bilinmez.
- Gosterilip tepki almayan postlar ayirt edilemez.
- Yakin arkadas/sesli oda sinyali yoktur.

### Feed V1: Rule-Based Personalized Feed

Kullanilir:

- Kanal affinity
- Author affinity
- Post quality
- Freshness
- Voice co-presence
- Basit exploration

Avantaj:

- Hemen uygulanabilir.
- Debug kolay.
- Aciklanabilir.

Risk:

- Agirliklar elle ayarlanir.
- Yeni pattern'leri kendi kendine ogrenmez.

### Feed V2: Learning-to-Rank

Yeterli event birikince model egitilir.

Tahmin hedefleri:

- `p_dwell_5s`: Kullanici postu 5 saniyeden fazla okuyacak mi?
- `p_reaction`: Reaction verecek mi?
- `p_reply`: Yorum yazacak mi?
- `p_hide`: Gizleyecek mi?
- `p_report`: Raporlayacak mi?

Skor:

```text
model_score =
  0.35 * p_dwell_5s
+ 0.25 * p_reaction
+ 0.20 * p_reply
+ 0.10 * p_save_or_share
- 0.30 * p_hide
- 0.60 * p_report
```

Model tipleri:

- Baslangic: logistic regression / gradient boosted trees
- Sonra: two-tower retrieval + ranking model
- Daha sonra: session-aware transformer veya sequence model

### Feed V3: Multi-Objective Feed

Sadece engagement degil, topluluk kalitesi de optimize edilir.

Ek hedefler:

- Kanal cesitliligi
- Sosyal bag guclendirme
- Yeni kanal kesfi
- Event katilimi
- Negative feedback azaltma
- Uzun vadeli retention

---

## Cold Start Stratejisi

Yeni kullanici icin veri yoktur. Feed baslangici su sinyallerle kurulur:

1. Onboarding'de secilen ilgi alanlari
2. Sehir veya tercih edilen kanallar
3. Genel trending postlar
4. Yeni kullanicilar icin guvenli/populer kanallar
5. Ilk 10-20 impression sonrasinda hizli adaptasyon

Cold start feed payi:

| Kaynak | Pay |
|---|---|
| Onboarding interest | %35 |
| City/community channels | %25 |
| Global trending | %20 |
| New user friendly channels | %10 |
| Exploration | %10 |

Ilk gun hedefi:

- Kullaniciya hizli sekilde 3-5 alakali kanal buldurmak.
- Ilk reaction/comment/voice join sinyalini almak.
- Sonraki feed'i bu sinyale gore daraltmak.

---

## Privacy ve Etik

Kisilesmis feed icin privacy basindan tasarlanmali.

Kurallar:

- Analytics event'lerinde `user_hash` kullan.
- DM icerigi asla toplama.
- Voice icerigi/transcript toplama; sadece sure ve overlap aggregate'i kullan.
- Profile view gibi hassas sinyalleri opt-out edilebilir yap.
- Kullaniciya "Kisilesmis feed'i kapat" ayari ver.
- Ham event retention 90-180 gun olsun.
- Feature tablolarinda aggregate tut.
- Kullanici hesabini silerse analytics verisi de silinebilir veya anonimlestirilebilir olmali.

Feed aciklamasi:

- Kullaniciya "Bunu neden goruyorum?" benzeri hafif aciklama verilebilir.
- Ornek: "Izmir kanalinda aktif oldugun icin", "Beraber sesli odada oldugun kisiden", "Benzer postlara tepki verdigin icin".

---

## Basari Metrikleri

Feed iyilesti mi anlamak icin tek metrik yetmez.

### Engagement Metrics

- Impression -> dwell 5s rate
- Impression -> reaction rate
- Impression -> reply rate
- Save/share rate
- Feed session duration
- Feed scroll depth

### Negative Metrics

- Hide rate
- Report rate
- Fast skip rate
- Notification opt-out rate
- Same-author fatigue
- Same-channel fatigue

### Retention Metrics

- D1/D7/D30 retention
- Weekly active users
- Sessions per user per week
- Voice join rate
- Channel revisit rate

### Diversity Metrics

- Unique channels in top 20
- Unique authors in top 20
- Exploration acceptance rate
- New channel follow/join rate

### Social Metrics

- Close friend post engagement
- Voice co-presence -> post engagement lift
- Mention/reply graph density
- Event co-attendance lift

---

## A/B Test Plani

Feed degisikligi A/B test edilmeden herkese acilmamali.

### Ilk Testler

1. **Chronological vs Rule-Based V1**
   - Hedef: dwell, reaction, reply artiyor mu?

2. **Exploration %5 vs %15**
   - Hedef: yeni kanal kesfi artarken hide rate artiyor mu?

3. **Voice proximity boost on/off**
   - Hedef: sesli odada beraber olunan kisilerin postlari daha iyi performans veriyor mu?

4. **Freshness weight low/high**
   - Hedef: yeni postlar ile kaliteli eski postlar arasinda en iyi denge.

### Test Guardrail'leri

- Hide/report rate artarsa rollout durdur.
- Dwell artarken reply/reaction dusuyorsa yorumla: kullanici okuyor ama katilmiyor olabilir.
- Tek kanal dominasyonu artarsa diversity penalty guclendir.
- Yeni kullanicilarda retention dusuyorsa cold start ayarlari ayrica test edilmeli.

---

## Uygulama Plani

### Sprint 1: Feed Data Foundation

Eklenir:

- MVP analytics event'leri
- `feed_loaded`
- `request_id`
- `model_version`
- `rank`
- Impression batching

Basari kriteri:

- Her feed request'i ile gosterilen postlar eslesebiliyor.
- Post bazli dwell ve reaction conversion hesaplanabiliyor.

### Sprint 2: Feature Tables

Olusturulur:

- `user_features_daily`
- `user_channel_features_daily`
- `user_author_features_daily`
- `post_features_hourly`
- `social_proximity_features_daily`

Basari kriteri:

- Bir kullanici icin top channels, top authors, voice proximity listesi cikiyor.
- Post quality score hesaplanabiliyor.

### Sprint 3: Rule-Based Feed V1

Eklenir:

- Candidate generation
- Rule-based scorer
- Re-ranking guardrail
- Exploration quota

Basari kriteri:

- For You feed kullaniciya ozel farklilasiyor.
- Debug icin her postun skor bilesenleri gorulebiliyor.

### Sprint 4: A/B Test ve Dashboard

Eklenir:

- Control/treatment split
- Feed quality dashboard
- Negative feedback dashboard
- Diversity dashboard

Basari kriteri:

- V1 feed chronological feed'e karsi olculebiliyor.
- Hide/report artisi yoksa kontrollu rollout yapilabiliyor.

### Sprint 5: Learning-to-Rank V2

Eklenir:

- Training dataset
- Offline model evaluation
- Online model serving veya precomputed scores
- Model version logging

Basari kriteri:

- Model, rule-based skordan daha iyi dwell/reaction/reply tahmini yapiyor.
- Online A/B testte guardrail metrikleri korunuyor.

---

## Ornek Feature Tablolari

### `user_channel_features_daily`

```text
user_hash
channel_id
date
session_count_1d
session_count_7d
duration_sec_7d
duration_sec_30d
posts_seen_7d
reaction_count_7d
comment_count_7d
avg_dwell_ms_7d
last_seen_at
channel_affinity_score
```

### `user_author_features_daily`

```text
user_hash
author_hash
date
author_posts_seen_30d
author_reactions_30d
author_replies_30d
voice_overlap_sec_30d
mentions_30d
profile_views_30d
author_affinity_score
```

### `post_features_hourly`

```text
post_id
channel_id
author_hash
created_at
age_minutes
impressions_1h
impressions_24h
avg_dwell_ms_24h
reaction_rate_24h
reply_rate_24h
hide_rate_24h
report_rate_24h
post_quality_score
```

### `feed_serving_log`

```text
request_id
user_hash
served_at
model_version
post_id
rank
score
score_components_json
candidate_source
surface
```

---

## Ornek Feed Skor Debug Ciktisi

Bir postun neden gosterildigini anlamak icin debug payload tutulabilir:

```json
{
  "post_id": 538503,
  "rank": 4,
  "score": 0.82,
  "candidate_source": "top_channel",
  "score_components": {
    "channel_affinity": 0.91,
    "author_affinity": 0.42,
    "predicted_interest": 0.78,
    "post_quality": 0.64,
    "freshness": 0.88,
    "social_proximity": 0.36,
    "exploration_boost": 0.00,
    "negative_feedback_penalty": 0.00,
    "repetition_penalty": 0.05
  },
  "explanation": "top_channel_high_dwell"
}
```

Bu debug verisi kullaniciya direkt gosterilmek zorunda degil; ekip icin feed kalitesini anlamayi kolaylastirir.

---

## Riskler

### Filter Bubble

Kullanici hep ayni kanallari gorur.

Cozum:

- Exploration quota
- Diversity guardrail
- Benzer ama ayni olmayan kanal onerileri

### Populerlik Dominasyonu

Zaten populer olan postlar daha da populer olur.

Cozum:

- Kisiye ozel affinity agirligi
- Yeni post freshness boost
- Kanal/yazar cap kurallari

### Sosyal Sinyal Hassasiyeti

Voice/DM/profile view gibi sinyaller privacy olarak hassastir.

Cozum:

- Hash
- Opt-out
- Icerik toplamama
- Aggregate feature kullanma

### Negatif Engagement Tuzagi

Drama veya tartisma yuksek dwell alabilir.

Cozum:

- Hide/report penalty
- Moderasyon sinyalleri
- Toxicity/abuse guardrail
- Uzun vadeli retention metriği ile optimizasyon

---

## Kisa Ozet

Ilk feed versiyonu icin onerilen yol:

1. MVP analytics event'lerini topla.
2. Kisi-kanal, kisi-yazar, post kalite ve sosyal yakinlik feature'larini uret.
3. Rule-based skor ile For You feed V1 cikar.
4. Re-ranking ile cesitlilik, tazelik, negatif feedback ve kesif dengesini kur.
5. `feed_loaded`, `post_impression`, `reaction_added`, `post_hidden` gibi event'lerle feed'i olc.
6. Yeterli veri birikince learning-to-rank Feed V2'ye gec.

Feed'in kalbi su olacak:

```text
Dogru kisiye,
dogru kanaldan,
dogru yazar veya sosyal cevresinden,
dogru zamanda,
fazla tekrar etmeden,
biraz da kesif birakarak
icerik gostermek.
```
