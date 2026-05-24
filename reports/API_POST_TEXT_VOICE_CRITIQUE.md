# API Post, Metin Kanalı ve Ses Kanalı Eleştirisi

Bu not, Swift istemcide görünen API kontratları ve `emsi_data_vault` içindeki veri dökümü üzerinden hazırlanmıştır. Backend kodu incelenmedi; bu yüzden çıkarımlar istemcinin kullandığı endpoint davranışlarına ve local veri şekline dayanır.

## Kısa Hüküm

API hızlı ürün çıkarmak için yeterli olmuş, fakat domain sınırları gevşek. Post, reply, text channel, voice room chat, reaction ve DM farklı davranışlara sahip olmasına rağmen yer yer aynı `channelId` / `post` modeliyle taşınıyor. Bu kısa vadede pratik; uzun vadede istemciyi backend tutarsızlıklarını yamayan ikinci bir backend'e çeviriyor.

En büyük teknik borçlar:

- Post okuma REST, post yazma SignalR, DM yazma REST. Aynı mesajlaşma ailesinde üç farklı model var.
- Reply sistemi `replyTo`, `replyToPost`, `subChannelInfo`, `get-reply-history` ve reply channel fallback arasında parçalanmış.
- Feed açılışında reply'li postlar için N+1 istek oluşabiliyor.
- API response şeması tutarsız olduğu için client çok sayıda alternatif alan adı decode ediyor.
- Voice room, voice presence, room chat ve kalıcı post feed aynı kanal kimliği etrafında fazla iç içe geçmiş.

## İncelenen Yüzey

Swift istemcide ana endpointler şunlar:

- `Channel/get-active-channel`
- `Channel/get-channel-by-id`
- `Channel/get-voice-channel-token`
- `Channel/subscribe-channel`
- `Post/get-posts-v2`
- `Post/get-post-by-id`
- `Post/get-reply-history`
- `Post/add-emoji`
- `Post/remove-emoji`
- `Post/get-posts-by-user`
- `DM/conversations`
- `DM/conversations/{id}/messages`
- SignalR hub: `chairohub`, target: `SendPost`

İlgili dosyalar:

- `emsi_swift_ios/emsi_swift/core/Networking/APIClient.swift`
- `emsi_swift_ios/emsi_swift/core/Repositories/CommunityRepository.swift`
- `emsi_swift_ios/emsi_swift/core/Repositories/MessagingRepository.swift`
- `emsi_swift_ios/emsi_swift/core/Services/PostRealtimeClient.swift`
- `emsi_swift_ios/emsi_swift/Features/Community/CommunityViewModel.swift`
- `emsi_swift_ios/emsi_swift/Features/Community/VoiceSessionController.swift`

Veri ölçeği:

- `emsi_data_vault/manifest.json`: 117 kanal, 960 emoji, 170 event, 166.709 post, 3.348 kullanıcı.
- `raw_posts`: 166.709 post, 84 aktif post kanalı, 14.384 attachment'lı post, 37.745 reply link'i, 1.226.978 toplam emoji reaction.
- Günlük ortalama: yaklaşık 319 post, pik gün: 2.212 post.
- En yoğun kanal: 42.535 post, 10.706 attachment, 885.999 reaction.

## Mantıklı Taraflar

### REST okuma + realtime yazma fikri temelde doğru

Feed'i REST ile almak ve yeni içeriği realtime yansıtmak doğru bir ürün refleksi. `Post/get-posts-v2` sayfalı feed için, SignalR ise anlık post/comment için tasarlanmış görünüyor.

Problem fikirde değil, uygulamada: client her post atışında SignalR bağlantısını açıp kapatıyor. Bu, realtime altyapıyı kalıcı event stream olarak değil, pahalı bir REST POST alternatifi gibi kullanmak demek.

### LiveKit seçimi ses kanalı için iyi

Ses/video/screen share gibi medya işlerini custom WebRTC ile yapmak yerine LiveKit'e bırakmak doğru. Token'ın `Channel/get-voice-channel-token` ile oda girişinde alınması, server'ın izinleri kontrol etmesini sağlar. Client'ın JWT içinden publish source izinlerini ayrıca okuması da iyi savunma.

### Kanal ağacı UI'a uygun

`Channel` ve `Subchannel` modeli text/voice ayrımını UI seviyesinde anlaşılır kılıyor. Kategoriler ve alt kanallar tek liste üzerinden gösterilebiliyor.

### Reaction endpointleri basit

`Post/add-emoji` ve `Post/remove-emoji` ayrı tutulmuş. Client optimistik update yapıyor, sonra feed'i yeniliyor. Kullanıcı hissi açısından iyi.

## Sorunlu Taraflar

### 1. SignalR post yazmak için yanlış kullanılıyor

`SignalRPostClient.sendPost` şu akışı yapıyor:

1. `negotiate`
2. WebSocket aç
3. SignalR handshake
4. `SendPost` invoke et
5. WebSocket'i kapat

Bu model hem latency hem maliyet hem hata yönetimi açısından kötü. Eğer bağlantı her post için açılıp kapanacaksa REST command endpoint daha ucuz, daha test edilebilir ve daha gözlemlenebilir olurdu.

Daha iyi seçenek:

- `POST /posts`
- `POST /posts/{postId}/replies`
- Response içinde server-created post dönmeli.
- `clientRequestId` veya idempotency key olmalı.
- Realtime bağlantı sadece broadcast için kalıcı kullanılmalı.

### 2. Reply domain'i parçalı

Reply için birden fazla gerçeklik var:

- Post içinde `replyTo`
- Post içinde `replyToPost`
- `subChannelInfo` ile reply channel
- `Post/get-reply-history`
- Reply history boşsa reply channel feed'i
- O da yoksa post detail'den tekrar reply channel bulma

Bu kadar fallback olması backend kontratının net olmadığını gösteriyor. Client'ın görevi "reply nerede saklanmış olabilir?" diye aramak olmamalı.

Daha iyi seçenek:

- Reply tek kaynakta modellenmeli: `postId`, `parentPostId`, `threadId`.
- `GET /posts/{id}/replies?cursor=...`
- Feed response içinde sadece `replyPreview` ve `replyCount` dönmeli.
- Reply channel gerekiyorsa bu internal implementation olmalı, public API kontratına sızmamalı.

### 3. Feed yükleme N+1 istek üretiyor

`loadPosts` önce feed'i alıyor. Sonra `replyCount > replies.count` olan her post için `fetchPostReplies` çağırıyor. Bu, 30 postluk feed'de reply'li post sayısı kadar ekstra request demek.

Maliyet etkisi:

- Daha çok API Gateway / backend request.
- Daha çok DB query.
- Daha yavaş feed açılışı.
- Mobilde daha fazla battery ve radio wake-up.
- Rate-limit ve timeout riski.

Daha iyi seçenek:

- Feed response `replyPreviewLimit=2` desteklemeli.
- Çok reply'li postlarda detail açılınca replies getirilmeli.
- Batch endpoint olabilir: `POST /posts/replies/batch` body: `{ postIds: [...] }`.

### 4. API şeması tutarsız

Client aynı alan için çok sayıda isim decode ediyor:

- `channelId`, `channelID`, `channel_id`
- `isSubscribed`, `isSubscribe`, `subscribed`, `isJoined`
- `body`, `content`, `text`, `message`, `description`
- `emojiList`, `emojis`, `reactions`
- `attachmentUrl`, `mediaUrl`, `fileUrl`, `imageUrl`

Bu istemci tarafında esneklik gibi görünür, ama gerçekte API kontratının zayıf olduğunu gösterir. Her yeni client aynı tolerans katmanını tekrar yazmak zorunda kalır.

Daha iyi seçenek:

- Versioned schema: `/v2/posts`, `/v2/channels`.
- Tek naming convention: camelCase.
- OpenAPI schema zorunlu.
- Backward compatibility server adapter'da çözülmeli, her client'ta değil.

### 5. Mention payload'u kullanılmıyor

`PostHubRequest` mention alanlarına sahip:

- `mentionList`
- `channelMentionList`
- `eventMentionList`
- `hashtagMentionList`

Fakat gönderimde hepsi boş array olarak gidiyor. Mention sadece body içinde `@@name@@` gibi parse ediliyorsa güvenilir değil. Kullanıcı adı değişebilir, display name çakışabilir, bildirim yanlış kişiye gidebilir.

Daha iyi seçenek:

- Client seçilen mention'ları ID olarak göndermeli.
- Body sadece render metni olmalı.
- Server mention validation yapmalı.

### 6. Ses kanalı ve text feed fazla karışmış

Voice room'a girince aynı `channelID` room chat/feed için de kullanılıyor. Pratik ama domain olarak kirli:

- Voice room: geçici medya oturumu
- Voice presence: anlık katılımcı durumu
- Room chat: oturum içi mesaj
- Post feed: kalıcı topluluk içeriği

Bunlar aynı varlık gibi davranınca moderation, retention, analytics ve maliyet yönetimi zorlaşır.

Daha iyi seçenek:

- `voiceRooms/{id}/token`
- `voiceRooms/{id}/presence`
- `voiceRooms/{id}/messages`
- Kalıcı post gerekiyorsa `linkedChannelId` veya `archivePolicy` ile açık ilişki.

### 7. Text kanala girince otomatik subscribe riskli

Text subchannel'a girerken kullanıcı subscribed değilse otomatik subscribe ediliyor. Bu ürün açısından "bakmak" ile "takip etmek" davranışını karıştırır.

Sonuç:

- Gereksiz notification artışı.
- Kullanıcının kanal listesi şişer.
- Subscription sinyali personalization için kirlenir.

Daha iyi seçenek:

- Giriş ayrı, subscribe ayrı aksiyon olmalı.
- İlk post/comment/reaction sonrası "ilgileniyor" sinyali üretilebilir.
- Notification opt-in açık olmalı.

## Maliyet Karşılaştırması

### Text feed

En ucuz katman normalde budur. API call ucuzdur; asıl maliyet tekrar yüklenen payload, DB query ve medya transferidir.

AWS API Gateway fiyatlamasında HTTP/REST çağrıları request ve data transfer üzerinden ücretlenir. REST örneği 5 milyon çağrı için request maliyetini $17.50 olarak gösteriyor; HTTP API örnekleri daha ucuz seviyededir.

Kaynak: https://aws.amazon.com/api-gateway/pricing/

### SignalR

SignalR doğru kullanıldığında fanout için değerli. Yanlış kullanıldığında, özellikle her post için bağlantı aç/kapat yapılıyorsa, REST'e göre gereksiz karmaşıklık ve bağlantı maliyeti getirir.

Azure SignalR dokümanına göre billing bağlantılar ve outbound messages üzerinden düşünülür; 2 KB üzeri mesajlar parçalara bölünüp birden fazla mesaj sayılır.

Kaynaklar:

- https://learn.microsoft.com/en-us/azure/azure-signalr/signalr-concept-messages-and-connections
- https://azure.microsoft.com/en-us/pricing/details/signalr-service/

### Voice / video

En pahalı alan burasıdır. LiveKit tarafında WebRTC dakika, concurrent connection, downstream data transfer ve varsa recording/export/transcode ayrı kalemlerdir. Audio-only makul kalabilir; video ve screen share hızla pahalılaşır.

LiveKit pricing sayfasında WebRTC minutes, concurrent connections ve downstream data transfer ayrı fiyatlanır. Billing dokümanı da kaynakların minimum dakika ve data transfer increment'leriyle ölçüldüğünü belirtir.

Kaynaklar:

- https://livekit.com/pricing
- https://docs.livekit.io/deploy/admin/billing/

### Medya upload / CDN

Attachment'lar sessiz maliyet üretir. Local veri dökümünde 14.384 attachment'lı post var. En yoğun kanalda tek başına 10.706 attachment görünüyor. Bu nedenle dosya upload, image resize, CDN cache hit ratio ve eski medya lifecycle policy API maliyetinden daha önemli hale gelebilir.

## Toplanması Gereken Voice/WebRTC Verileri

LiveKit Cloud, self-host LiveKit, Cloudflare TURN veya Cloudflare SFU kararı tahminle verilmemeli. Önce gerçek voice kullanımını ölçmek gerekir. Minimum event/metric seti:

- Günlük toplam voice room dakika.
- Participant-minute: her kullanıcının odada kaldığı dakika toplamı.
- Ortalama oda kişi sayısı.
- Peak concurrent participant: aynı anda bağlı en yüksek kişi sayısı.
- TURN relay oranı: bağlantıların yüzde kaçı relay üzerinden geçti.
- Audio, video ve screen share kullanım oranları.
- Oda başına ortalama süre.
- Connection fail oranı.
- Reconnect oranı.
- Ortalama reconnect süresi.
- ICE failure oranı.
- Oda oluşturma, odaya katılma ve odadan ayrılma sayıları.
- Room idle süresi: odada kimse yokken oda ne kadar açık kaldı.
- Cihaz/platform kırılımı: iOS, macOS, Android, web.
- Ağ tipi kırılımı: Wi-Fi, cellular, kurumsal ağ veya bilinmeyen.
- Ülke/şehir veya region kırılımı.

Bu metrikler olmadan maliyet tahmini eksik kalır. Örneğin audio-only ve düşük TURN relay oranı varsa self-host LiveKit çok ucuz olabilir. Video/screen share yaygınsa veya TURN relay oranı yüksekse bandwidth ve relay maliyeti hızla büyür.

## Önerilen Mimari

### Post ve reply

```text
POST /v2/posts
POST /v2/posts/{postId}/replies
GET  /v2/feeds/channel/{channelId}?cursor=...&limit=30&include=replyPreview,reactions
GET  /v2/posts/{postId}
GET  /v2/posts/{postId}/replies?cursor=...&limit=50
POST /v2/posts/{postId}/reactions
DELETE /v2/posts/{postId}/reactions/{emojiId}
```

Command response mutlaka created/updated entity dönmeli:

```json
{
  "post": {
    "id": 538503,
    "channelId": 24004,
    "body": "...",
    "createdAt": "2026-05-23T15:06:24.61154",
    "author": {},
    "reactionSummary": [],
    "replyCount": 0
  }
}
```

### Realtime

Tek kalıcı bağlantı kullanılmalı:

```text
post.created
post.updated
post.deleted
reaction.updated
reply.created
channel.presence.updated
voiceRoom.presence.updated
```

Client post yazmak için realtime bağlantı açmamalı; post yazmak REST command ile olmalı. Realtime sadece diğer client'lara değişimi yaymalı.

### Channel

Channel domain'i sadeleşmeli:

```text
ChannelCategory
TextChannel
VoiceRoom
```

`isVoiceChannel` boolean'ı yerine açık `type` kullanılmalı:

```json
{
  "id": 15401,
  "type": "voiceRoom",
  "parentId": 15396,
  "name": "Emsi Lounge",
  "presence": {
    "participantCount": 3
  }
}
```

### Voice

```text
POST /v2/voiceRooms/{roomId}/join
DELETE /v2/voiceRooms/{roomId}/leave
GET /v2/voiceRooms/{roomId}/token
GET /v2/voiceRooms/{roomId}/presence
GET /v2/voiceRooms/{roomId}/messages?cursor=...
```

Voice maliyeti için server tarafında zorunlu kurallar:

- Idle room cleanup.
- Video/screen share default kapalı.
- Room başına max participant.
- Token TTL kısa.
- Presence heartbeat düşük frekanslı.
- Audio-only odalar için ayrı policy.
- Recording/export explicit opt-in.

## LiveKit Maliyetini Azaltma Planı

LiveKit maliyetini düşürmenin ana yolu "daha ucuz vendor" aramak değil, pahalı medya davranışlarını ürün kuralı haline getirip sınırlamaktır. En pahalı kalemler genelde video, screen share, yüksek oda concurrency'si, TURN relay ve boşta açık kalan odalardır.

### İlk release policy

İlk sürüm için en ucuz ve kontrollü varsayılanlar:

- Voice room default audio-only açılmalı.
- Video sadece belirli kanallarda veya moderator izniyle açılmalı.
- Screen share default kapalı olmalı; event/admin rolüyle açılmalı.
- Recording kapalı olmalı; açılırsa oda bazlı explicit opt-in olmalı.
- Boş odalar 60-120 saniye içinde kapatılmalı.
- Token TTL 10-30 dakika arası olmalı.
- Room başına max participant limiti konmalı.
- Büyük odalar herkesin yayın yaptığı oda değil, stage/listener modeliyle çalışmalı.
- Presence heartbeat gereksiz sık olmamalı.

Bu policy ürün kalitesini çok bozmaz ama maliyeti ciddi azaltır. Çünkü audio-only kullanımda data transfer düşük kalır; video ve screen share ise aynı kullanıcı sayısında maliyeti katlayabilir.

### Özellik bazlı maliyet etkisi

| Karar | Düşürdüğü maliyet | Risk |
| --- | --- | --- |
| Audio-only default | WebRTC dakika başına data transfer | Video isteyen kullanıcı için ekstra aksiyon gerekir |
| Video limitleri | Downstream bandwidth ve CPU | Sosyal deneyim daha sade kalır |
| Screen share kısıtı | En ağır outbound trafiklerden biri | Event deneyimi için rol/izin tasarımı gerekir |
| Idle cleanup | Boş room dakika ve kaynak tüketimi | Çok agresif olursa kullanıcı geri döndüğünde oda yeniden açılır |
| Kısa token TTL | Açık kalan yetkisiz session riski ve gereksiz kullanım | Token refresh akışı sağlam olmalı |
| Max participant | Peak concurrency | Büyük etkinlikler için ayrı mod gerekir |
| Stage/listener modeli | Herkesin publish etmesini engeller | UI'da speaker/listener ayrımı gerekir |
| TURN oranını düşürme | Relay bandwidth | Ağ/firewall sorunlarını iyi izlemek gerekir |

### TURN kullanımını azaltma

TURN pahalılaşır çünkü medya relay üzerinden geçer. Bu yüzden TURN "normal yol" değil, fallback olmalı.

Yapılması gerekenler:

- Self-host LiveKit sunucusu public IP ile doğrudan erişilebilir olmalı.
- LiveKit domain'i Cloudflare normal proxy arkasına alınmamalı; DNS-only kalmalı.
- UDP media portları açık olmalı.
- TCP/TLS fallback açık olmalı ama ana yol UDP olmalı.
- Kurumsal ağlarda fail eden kullanıcılar için TURN fallback tutulmalı.
- TURN relay oranı düzenli izlenmeli.

Karar eşiği olarak: TURN relay oranı düşükse self-host LiveKit ucuz kalır. TURN relay oranı sürekli yüksekse sorun genellikle mimari veya network erişimindedir; sadece daha ucuz TURN aramak ana problemi çözmez.

### Cloudflare ile ucuzlatma sınırı

Cloudflare normal CDN/proxy, LiveKit SFU trafiğinin önüne konacak bir HTTP cache/proxy değildir. Cloudflare iki yerde mantıklı olabilir:

- API, web, asset ve statik trafik için normal Cloudflare proxy.
- TURN fallback veya Cloudflare'in kendi Realtime/SFU ürünü için ayrı bir medya kararı.

Cloudflare TURN kullanmak, LiveKit'i ortadan kaldırmaz; sadece relay gereken bağlantılarda TURN maliyetini ve erişilebilirliği etkiler. Cloudflare'in kendi Realtime SFU ürününe geçmek ise LiveKit self-host kararından farklı bir mimari geçiştir.

### Ne zaman self-host, ne zaman cloud?

Pratik karar:

- Kullanım belirsizse: önce LiveKit Cloud ile 2-4 hafta ölç.
- Kullanım audio-heavy ve predictable ise: AWS'de tek EC2 self-host LiveKit mantıklı.
- Bandwidth AWS'de pahalılaşırsa: LiveKit'i daha ucuz bandwidth sunan ayrı bir VPS/provider'a taşı, API ve DB AWS'de kalabilir.
- Multi-region, yüksek availability ve operasyon yükünü azaltmak öncelikse: LiveKit Cloud daha mantıklı kalabilir.

Bu projedeki mevcut ölçek için en mantıklı başlangıç: API/PostgreSQL tarafını sade tutup, LiveKit'i önce kontrollü audio-only policy ile çalıştırmak. İlk ayın voice metrikleri geldikten sonra LiveKit Cloud mu self-host mu kararı gerçek veriye göre verilmeli.

## Öncelik Sırası

1. Post/reply command endpoint ekle; SignalR'ı post yazma transport'u olmaktan çıkar.
2. Feed response'a `replyPreview` ekle; N+1 reply fetch'i bitir.
3. API schema'yı v2 altında sabitle; client'taki alan adı fallback'lerini azalt.
4. Mention'ları ID bazlı payload'a taşı.
5. Voice room ile text/post channel domain'lerini ayır.
6. LiveKit için audio-only default, idle cleanup, kısa token TTL ve video/screen share izinlerini uygula.
7. Voice/WebRTC metriklerini topla; Cloud, self-host veya farklı provider kararını gerçek kullanıma göre ver.
8. Medya için resize, CDN cache ve lifecycle policy metriklerini takip et.
9. Subscription davranışını açık kullanıcı aksiyonu yap.

## Sonuç

Mevcut API "çalışır" durumda, ama fazla tolerans istemcide. Bu, her yeni platformda aynı karmaşıklığı tekrar üretir. En büyük tasarım kazancı yeni feature eklemekten değil, post/reply/channel/voice domain sınırlarını netleştirmekten gelir. En büyük maliyet kazancı ise API Gateway request sayısından çok N+1 istekleri, gereksiz full refresh'leri, attachment transferini ve voice/video dakikalarını azaltmaktan gelir.
