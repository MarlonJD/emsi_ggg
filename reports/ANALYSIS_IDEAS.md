# EMSI Data Vault — Üretilebilecek Grafik & Analiz Başlıkları

> Bu doküman `emsi_posts_vault.sqlite` üzerinden çıkarılabilecek tüm grafik ve analiz fikirlerini başlık olarak listeler. Bir kısmı `tools/build_full_report.py` ve `tools/build_instagram_slides.py` içinde zaten üretildi (✅ işaretli). Geri kalanı backlog'tur.

**Veri kapsamı:** 166.709 post · 2.834 kullanıcı · 84 aktif kanal · 1.226.978 tepki · 170 etkinlik · 2024-12 → 2026-05

---

## 1. Zaman Analizi (Temporal)

- ✅ Aylık post hacmi trendi (line/area chart)
- ✅ Saat × Gün aktivite ısı haritası
- ✅ Sezonsallık — yıllar arası aylık karşılaştırma
- Haftalık post hacmi (rolling 7-day average)
- Günlük post hacmi tam zaman serisi
- Saat dilimi dağılımı (sabah / öğle / akşam / gece)
- Hafta içi vs hafta sonu karşılaştırma (donut + saat dağılımı)
- "Gece kuşları" vs "sabah kuşları" — kullanıcı bazında saat profili
- Tatil günleri etkisi (resmi tatillerde hacim düşüyor mu?)
- Cuma akşamı / Pazartesi sabahı pik-dip analizi
- İlk post saati × son post saati (her gün topluluk ne zaman uyanıyor?)
- Gün başına ortalama aktif saat aralığı
- Sessizlik anları (en az post atılan saat dilimleri)
- Yılbaşı / bayram / büyük gündem günlerinde hacim spike'ları
- Etkinlik tarihinden 24 saat önce / sonra hacim eğrisi

## 2. Sentiment / Duygu Analizi

- ✅ Genel mutluluk skoru (% pozitif / pozitif+negatif)
- ✅ Aylık pozitif vs negatif tepki hacmi
- ✅ Aylık mutluluk skoru trendi
- ✅ En mutlu / mutsuz 10 gün
- Haftalık mutluluk skoru
- Kanal × mutluluk skoru sıralaması (✅ kısmen — top/bottom 8)
- Kullanıcı × mutluluk skoru (en çok pozitif tepki alan vs en çok negatif)
- Şehir × mutluluk skoru
- Saat × gün × mutluluk ısı haritası (üç boyutlu)
- Etkinlik öncesi → sonrası sentiment kayması
- Anomali tespiti — mutluluk skorunun ani düştüğü günler
- Reply'lardaki sentiment vs root post sentiment farkı
- En "toksik" kullanıcılar (en yüksek negatif tepki çeken)
- En "wholesome" kullanıcılar (en yüksek pozitif tepki çeken)
- Sentiment'in haftanın günlerine göre dağılımı
- Konu × sentiment ısı haritası (X konusu hangi duyguyla konuşuluyor?)
- Pozitif/negatif kelime tabanlı NLP sentiment (emoji'ye ek olarak)
- Mevsimsel mutluluk (yaz daha mutlu, kış daha küçük tepki?)

## 3. Şehir / Coğrafi Analiz

- ✅ Şehir × post sayısı bar chart
- ✅ Şehir × tekil kullanıcı sayısı
- ✅ Şehir × kullanıcı başına post (üretkenlik)
- ✅ Şehir × Etkinlik tipi ısı haritası
- ✅ Şehir × top 3 etkinlik kategorisi (Instagram slide 10)
- Şehir × ortalama tepki / post
- Şehir × mutluluk skoru kıyaslama
- Şehir × en aktif saat dilimi (Ankara akşamcı mı?)
- Şehir × günün dağılımı (radar chart)
- Şehir × top 5 kanal
- Şehir × yeni kullanıcı kazanımı (cohort × şehir)
- Şehir × tier dağılımı (hangi şehirde Kamp daha popüler?)
- Çapraz şehir aktivitesi — bir kullanıcı kaç farklı şehir kanalında aktif?
- Yeni / büyüyen şehir tespiti (relative growth)
- Şehir kanalları arası "rekabet" / overlap
- Şehir × etkinlik mention yoğunluğu
- Şehir × reply oranı

## 4. Kullanıcı Analizi

- ✅ Engagement piramidi (1, 2-5, 6-20, 21-100, 101-500, 500+, 2000+ buckets)
- ✅ Top 15 aktif kullanıcı
- ✅ Top 20 mention edilen kullanıcı
- ✅ Username tier analizi (Kamp, Yıldız, Parıltı, Elmas, Kalp, Düz)
- Top 50 reply alan kullanıcı
- Top 50 reply atan kullanıcı (en sosyal yorumcu)
- Top 50 farklı kişiyi mention eden
- Tier × tepki ortalaması karşılaştırması
- Kullanıcı yaşam döngüsü (ilk post → son post — kaç gün aktif)
- Cohort retention matrix (hangi ay gelenler hâlâ aktif?)
- "Comeback" kullanıcılar (uzun ara verip dönen)
- Churn rate (son 30 günde post atmayan)
- "Eko odası" kullanıcılar (tek kanalda yazan)
- "Gezgin" kullanıcılar (10+ farklı kanalda yazan)
- Ortalama post / kullanıcı kanal başına
- Kullanıcı × ilk yazdığı kanal dağılımı
- Kullanıcı × ortalama post uzunluğu (kısa vs uzun yazan)
- "Power user" tanımı ve karakteristikleri
- En geç saatte aktif olan top 20 kullanıcı (gece 03:00 sonrası)
- Username uzunluk dağılımı
- Username pattern analizi (sayı + harf, sadece harf, vs.)
- Profil pic kullanım oranı
- Renk dağılımı (user_name_color)
- Deleted user oranı ve aktivite payı
- Bayram tatillerinde aktif olanlar (öne çıkan profil)
- Tek başına post hacminin büyük yüzdesini taşıyanlar (Pareto)

## 5. Kanal Analizi

- ✅ Top 25 kanal hacim sıralaması
- ✅ Kanal sentiment sıralaması (en pozitif / en düşük 8)
- Kanal × ortalama post uzunluğu
- Kanal × tepki yoğunluğu (tepki / post oranı)
- Kanal × reply oranı (en "tartışmacı" kanallar)
- Kanal × ortalama post / kullanıcı
- Kanal × yeni kullanıcı çekim oranı (her ay yeni gelenlerin ne kadarı bu kanaldan başlıyor)
- Kanal × günün saati dağılımı (her kanalın "saat parmak izi")
- Kanal × hafta günü dağılımı
- Kanal lifetime aktivite eğrisi (her kanal başlangıçtan bugüne nasıl gelişti)
- "Yükselen" kanallar (son 30 günde hacmi en çok artan)
- "Düşen" kanallar (terk edilen)
- "Sessiz" kanallar (düşük etkileşim)
- Kanal × mention yoğunluğu (kanalın postlarında ne kadar @ var)
- Kanal × emoji çeşitliliği (her kanalın imza emoji setleri)
- Kanal × en sık 20 kelime (wordcloud per channel)
- Kanal × etkinlik tipi
- Kanal × şehir ilişkisi (sadece İzmir'e aitler vs herkesin yazdığı)
- Kanal yaşı (ilk vs son post)
- Kanal × ortalama emoji_kind_count (tek emoji mi, çeşitli mi?)

## 6. Etkinlik Analizi

- ✅ Etkinlik tipi dağılımı (16 kategori, 170 etkinlik)
- ✅ Şehir × etkinlik tipi ısı haritası
- ✅ En popüler 15 etkinlik (mention)
- ✅ En çok pozitif tepki alan 15 etkinlik
- ✅ Etkinlik takvimi (aylık etkinlik sayısı)
- Etkinlik tipi × sezonsallık (yazın piknik, kışın kapalı alan?)
- Etkinlik öncesi mention zaman serisi (her etkinliğin "hype" eğrisi)
- Etkinlik sırası / sonrası mention dağılımı
- Etkinlik × tahmini katılımcı (mention sayısından çıkarım)
- Tekrarlayan etkinlik formatları (X yıllık etkinlik, sezon finali, vs.)
- Etkinlik isim uzunluğu × popülerlik
- Etkinlik tipi × ortalama mutluluk skoru
- Etkinlik takvimi heatmap (yıl × ay × etkinlik sayısı)
- Etkinlik × organize eden kanal
- Etkinlik × şehir başına başarı oranı (mention / etkinlik)
- En "ses getiren" etkinlik formatları
- En çok ilan edildiği halde mention almayan etkinlikler
- Hafta sonu vs hafta içi etkinlik dağılımı
- Etkinlik mention'larında en çok geçen kullanıcılar (organizatörler)

## 7. İçerik / NLP Analizi

- ✅ Top 15 şikayet konusu (anahtar kelime taraması)
- ✅ Top 15 sevilen konu (pozitif kategori)
- Post uzunluk dağılımı (histogram, ortalama 66 karakter)
- En çok kullanılan 100 kelime (wordcloud)
- En çok kullanılan 2-gram / 3-gram
- Hashtag (#) frekansı
- @ mention sıklığı
- Linkli post oranı (URL içeren)
- Attachment'lı post oranı (medya)
- Soru (?) içeren post oranı (yardım talebi göstergesi)
- ALL CAPS post oranı (bağırma göstergesi)
- Türkçe karakter kullanımı vs ASCII'leşme
- Emoji kullanım yoğunluğu
- "Tek kelime" post oranı (lol, evet, hahaha)
- Argo / küfür frekansı (filtreli)
- "Yeni jargon" tespiti (son 30 günde patlayan kelimeler)
- Konu × zaman trendi (X konusu son aylarda artıyor mu?)
- Konu × şehir (X şehirde Y konusu daha çok)
- Konu × kanal
- Spam tespit (aynı içerikli birden fazla post)
- Reply içeriği vs root içerik uzunluk farkı
- En sık atfedilen 50 post (alıntılanan iconic postlar)
- Topluluğun "ortak hafıza" anları

## 8. Reply / Tartışma Dinamikleri

- ✅ Reply oranı (toplam, %22.6)
- ✅ En çok reply alan 10 post
- Thread derinliği — max reply zinciri uzunluğu
- Ortalama thread derinliği kanal başına
- Reply hızı (postan kaç saat içinde ilk reply geliyor?)
- "Cold" postlar (24 saat içinde reply almayanlar)
- Mention → Reply dönüşüm oranı
- Kullanıcı × reply ağı (network grafiği)
- "Çift" konuşmalar (2 kişi arası uzun thread'ler)
- En "ağ"lı kullanıcılar (en çok farklı kişiye reply atan)
- Reply'larda sentiment vs root post sentiment farkı
- Reply uzunluğu vs root uzunluğu
- Thread × kanal dağılımı (en uzun tartışmalar nerede?)
- "Self-reply" oranı (kullanıcının kendi postuna reply'i)
- Thread içinde kullanıcı çeşitliliği (kaç farklı kişi katılıyor)

## 9. Emoji / Tepki Analizi

- ✅ Toplam tepki sayımı
- Top 100 emoji (mevcut view: v_emoji_counts)
- Emoji × kanal (her kanalın favori emojisi)
- Emoji × konu çapraz tablo (X konusu hangi emoji ile)
- Custom EMSI emoji vs standart emoji oranı
- Emoji çeşitlilik trendi (kaç farklı emoji aktif?)
- En sevilen 10 EMSI özel emojisi
- Emoji × kullanıcı tipi (Kamp kullanıcılarının imza emojileri)
- Emoji × zaman trendi (hangi emoji ne zaman popülerdi?)
- Tepki / post oranının zaman içinde değişimi
- "Sessiz" postlar oranı (0 tepki)
- Viralite eşiği (post ne zaman "viral" sayılır — top %1)
- Tek emoji vs çok çeşit emoji alan post farkı
- Emoji × etkinlik tipi
- Emoji × sentiment matrisi

## 10. Mention / Ağ Analizi

- ✅ Top 20 en çok mention edilen
- En çok @ atan top 50 kullanıcı
- Karşılıklı mention çiftleri (X ↔ Y arkadaş ağı)
- Mention concentration (top %1 kullanıcı toplam mention'ın % kaçını alıyor)
- Channel mention network (hangi kanal hangi kanalı mention ediyor)
- Event mention network
- "Hub" kullanıcılar (network merkezindekiler)
- Mention cluster analizi (komünite tespiti)
- "Bridge" kullanıcılar (cluster'lar arası köprü)
- User × channel bipartite graph
- Mention sayısı × tepki sayısı korelasyonu
- Etkinlik mention'larında en çok geçen organizatörler

## 11. Cohort / Retention

- ✅ Aylık yeni kullanıcı cohort'u
- Cohort retention matrix (Aralık'ta gelen Mart'ta hâlâ aktif mi?)
- Cohort × ilk kanal (yeni gelenler nereye yazıyor?)
- Cohort × ilk haftadaki aktivite
- Cohort × ilk ay tepki ortalaması
- Cohort × mutluluk skoru karşılaştırma
- Cohort × şehir dağılımı
- 30/60/90 günlük retention rate
- "Power user" olma yolu (kaç günde 100. posta ulaşıyorlar?)
- Cohort × tier dönüşüm (Düz isim → Kamp etiketli olma süresi)

## 12. Anomali / Spike Tespiti

- Ani post artışı olan günler (z-score)
- Ani şikayet artışı (uygulama hatası ile çakışan günler)
- Ani sentiment düşüşü
- "Yeni viral kelimeler" — bir günde popüler olan
- Bir kanalın ani değişimi (gelen / giden post)
- Etkinlik öncesi / sırası hacim patlaması
- Trend kelime tespiti (önceki haftaya göre %X+ artan)
- Outlier postlar (ortalama 7 tepki, bu 1000+)
- Outlier kullanıcılar (alışılmadık post sayısı)

## 13. Karşılaştırma / Cross-section

- ✅ Kamp tier vs Düz isim (Instagram)
- İstanbul vs Ankara vs İzmir tüm metrikler radar chart
- 2025 vs 2026 yıl karşılaştırma tüm metrikler
- Hafta içi vs hafta sonu sentiment + hacim
- Tek post atan vs süper kullanıcı tepki yoğunluğu
- Reply vs Root post karşılaştırma (sentiment, uzunluk, tepki)
- Yaz (Haz-Ağu) vs kış (Ara-Şub) ayları
- Akşam (17-23) vs sabah (07-12) aktiviteleri
- Şehir × Saat (İstanbul gece kuşu mu?)
- Şehir × Tier (hangi şehirde Kamp daha popüler?)
- Cohort × Şehir
- Etkinlik tipi × günün saati
- Kullanıcı tipi × mutluluk
- Sentiment × etkinlik öncesi/sonrası

## 14. Kalite Metrikleri

- Spam tespit (aynı/benzer içerikli postlar)
- Düşük kaliteli post oranı (1-2 kelime)
- Yüksek kaliteli post (uzun + mention'lı + tepkili)
- "Wholesome" oran (pozitif tepki / negatif tepki)
- Toksisite indeksi (negatif tepki çeken post oranı)
- Bot şüphesi (anormal post hızı)
- Editlenmiş post sayısı (varsa flag)
- Silinmiş user payı

## 15. Davranışsal / Predictive

- Kullanıcı yaşam döngüsü pattern (yeni → aktif → süper → churn)
- Etkinlik öncesi davranış pattern'i (3 gün önce posting paterni)
- Hafta sonu post atma olasılığı (kullanıcı tipi başına)
- "Power user" karakteristikleri (ortak özellikleri)
- Viralite tahmini (hangi post türü viral olur — uzunluk, mention, saat)
- Yeni kullanıcının "kalıcı" olma olasılığı (ilk 7 gün davranışından)
- Churn predict (son aktivite paterni)
- En verimli post saati öneri (etkileşim için)

## 16. Network / Graph

- User mention graph (kim kime atıyor — full network)
- Channel co-occurrence (hangi kanallar birlikte mention)
- User × channel bipartite graph
- User community detection (Louvain / Leiden algoritmaları)
- Bridge users (cluster'lar arası köprü)
- Centrality metrikleri (betweenness, eigenvector)
- Görselleştirilmiş ağ grafiği (Gephi / NetworkX export)
- Kanal × kanal Jaccard benzerlik matrisi (aynı kullanıcı havuzu)

## 17. Hashtag / Trend

- Hashtag frekansı (varsa)
- Hashtag × zaman trendi
- Trending konu tespiti (rolling window)
- "Bir kez patlayan" vs "kalıcı" konular
- Sezonsal konular (yılbaşı, bayram, sınav dönemi)
- Topluluk "gündemi" — son 7 gün vs son 30 gün karşılaştırma

## 18. Profil / Profil-fotoğrafı

- ✅ Username pattern analizi (Kamp vs Düz)
- Profile pic kullanım oranı
- Avatar kullanan vs default kullanan engagement farkı
- Username uzunluk dağılımı
- En uzun / en kısa username
- Username karakter çeşitlilik (sadece harf, sayı içeren, emoji içeren)
- Renk dağılımı (user_name_color)
- "Renkli" kullanıcı vs default
- Username değişikliği tespiti (eğer sat tarihçesi varsa)
- Username × etkileşim oranı

## 19. Özel / Eğlenceli

- "Topluluğun ortak hafızası" — en çok atıfta bulunulan post
- "Yarınki gündem" tahmini (trend kelimelerden)
- "Topluluk takvimi" — yıl boyu önemli tarihler
- En geç saatte aktif olan top 20 kullanıcı
- Ortalama yanıt verme süresi
- Ortak ilgi alanı cluster'ları
- "Yeni jargon" kelimeler (son 30 günde patlayan)
- En tartışmalı 10 post (hem pozitif hem negatif yüksek tepki)
- En "garip" emoji kombinasyonu
- Topluluk içi "in-joke" tespiti (sadece bu toplulukta anlam kazanan kelime)
- "Bu topluluğa özel" 50 kelime (genel Türkçeden anormal sıklıkta geçenler)
- Topluluk "ana karakteri" — bir hafta boyunca en çok konuşulan
- "Hayalet" kanallar (resmi kanal listesinde olup hiç post yok)

## 20. Operasyonel / Ürün Ekibi İçin

- Şikayet konularının zaman içinde değişimi (ürün etkisi)
- Crash/hata postlarının kanal × saat × cihaz patternleri
- Yeni özellik launch sonrası feedback
- Bildirim sorunu raporlamalarının pikleri
- Login/SMS sorunu trendi
- "Yardımlaşma" kanalında en sık sorulan 30 soru (FAQ adayı)
- Etkinlik iade / iptal şikayetlerinin moderasyon önceliği
- Anomali alarm — şikayet konusu Z-score eşik üstüne çıkınca

---

## Statü Özeti

| Kategori | Toplam Fikir | ✅ Üretildi | Backlog |
|---|---|---|---|
| Zaman | 14 | 3 | 11 |
| Sentiment | 17 | 4 | 13 |
| Şehir | 17 | 5 | 12 |
| Kullanıcı | 26 | 4 | 22 |
| Kanal | 19 | 2 | 17 |
| Etkinlik | 18 | 5 | 13 |
| İçerik / NLP | 22 | 2 | 20 |
| Reply | 15 | 2 | 13 |
| Emoji | 14 | 1 | 13 |
| Mention / Ağ | 12 | 1 | 11 |
| Cohort | 10 | 1 | 9 |
| Anomali | 9 | 0 | 9 |
| Karşılaştırma | 14 | 1 | 13 |
| Kalite | 8 | 0 | 8 |
| Davranışsal | 8 | 0 | 8 |
| Network | 8 | 0 | 8 |
| Hashtag | 6 | 0 | 6 |
| Profil | 10 | 1 | 9 |
| Eğlenceli | 13 | 0 | 13 |
| Operasyonel | 8 | 0 | 8 |
| **TOPLAM** | **268** | **32** | **236** |

---

## Hızlı Öncelik Önerisi (sonraki sprintler için)

**Mutlaka eklenmeli (yüksek değer / düşük efor):**
- Cohort retention matrix (mevcut data ile kolay)
- Kanal × günün saati ısı haritası (kanal parmak izi)
- Top 50 wordcloud (NLP basit)
- Reply hızı dağılımı
- Anomali tespiti — z-score bazlı (otomatik alarm)
- Hafta içi vs hafta sonu sentiment + hacim
- Kullanıcı yaşam döngüsü (cohort × ay × hâlâ aktif?)
- En "wholesome" / en "toksik" 10 kullanıcı

**Yüksek değer / orta efor:**
- Mention network grafiği (Gephi'ye export)
- Spam / duplicate post tespiti
- "Yükselen" vs "düşen" kanal listesi
- En verimli post saati önerisi
- Cohort × ilk kanal analizi
- Etkinlik öncesi/sonrası mention zaman eğrisi (per event)
- Konu × zaman trendi (rolling 30 gün)

**Stratejik (orta-yüksek efor):**
- Community detection (Louvain) — kim hangi gruba ait
- Sentiment tahmini (post içeriği → bekleyen tepki sayısı)
- Churn risk score (her kullanıcı için)
- Şikayet otomatik kategorizasyon (anahtar kelime + ML)
- Yeni viral kelime tespit pipeline'ı (haftalık)
- Topluluk "ortak hafıza" havuzu (en çok atıfta bulunulan post tarihçesi)

---

## Veri Eklemeleri Gerekirse

Aşağıdaki ek veri kaynakları açılırsa daha çok analiz yapılabilir:

- **Resmi feedback tablosu** (`admin/get-all-feedbacks`) — gerçek şikayetler
- **Etkinlik katılımcı listesi** — mention yerine gerçek katılım
- **Kullanıcı profil meta** — şehir, üniversite, kayıt tarihi, oryantasyon kohortu
- **Post edit/delete tarihçesi** — sat_post_content versiyonları
- **Notification açma oranı** — engagement detay
- **In-app ekran görüntüleme süresi** — passive engagement
- **Push bildirim metrikleri** — bildirim → uygulama açma

---

_Notlar `tools/build_full_report.py` ve `tools/build_instagram_slides.py` ile aynı veri kaynağını paylaşır. Yeni bir bölüm eklemek için bu dosyaya konu başlığını işleyip uygun chart fonksiyonunu eklemek yeterli._
