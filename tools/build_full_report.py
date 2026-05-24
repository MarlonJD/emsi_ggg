"""
EMSI Veri Vault — Geniş Kapsamlı Topluluk Sağlığı Raporu

Çıktı: reports/emsi_full_rapor.pdf

İçerik (bölümler):
 1. Kapak + KPI özet
 2. Genel Bakış & Aylık Trend
 3. Şehir Kırılımı
 4. Mutluluk / Mutsuzluk Endeksi (toplam ve aylık)
 5. Saat × Gün Aktivite Isı Haritası
 6. Kullanıcı Engagement Piramidi
 7. Kullanıcı Tier Analizi (🏕️ Kamp, ⭐ Yıldız, ✨ Parıltı, 💙 Kalp, Düz)
 8. Top 15 En Aktif Kullanıcı + Top 20 En Çok Mention Edilen
 9. Top 25 Kanal & Kanal Sentiment Sıralaması
10. Etkinlik Tipleri Otomatik Kategorizasyon
11. Şehir × Etkinlik Tipi Isı Haritası
12. En Çok Mention Edilen 15 Etkinlik (popülerlik)
13. En Mutlu Olunan Etkinlikler (Top 15)
14. Etkinlik Takvimi (Aylık ve Şehirlere göre)
15. En Viral 10 Post
16. Reply / Tartışma Dinamikleri
17. Top 15 Şikayet Konusu (detaylı)
18. En Sevilen 15 Konu (post içeriği taraması)
19. Cohort Analizi — Aylık yeni kullanıcı kazanımı
20. En Mutlu / Mutsuz 10 Gün
21. Sezonsallık & Yıllık Karşılaştırma
22. Genel Sonuç & Notlar
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


# ---------------------------------------------------------------------------
# Konfigürasyon
# ---------------------------------------------------------------------------

ROOT = Path("/Users/marlonjd/Developer/mobile/emsi_swift")
DB_PATH = ROOT / "emsi_data_vault" / "emsi_posts_vault.sqlite"
REPORTS_DIR = ROOT / "reports"
OUTPUT_PDF = REPORTS_DIR / "emsi_full_rapor.pdf"
FIGURES_DIR = REPORTS_DIR / "figures_full"

# Tasarım dili
COLOR_INK = colors.HexColor("#0F172A")
COLOR_MUTED = colors.HexColor("#475569")
COLOR_ACCENT = colors.HexColor("#2563EB")
COLOR_ACCENT_2 = colors.HexColor("#7C3AED")  # mor
COLOR_POS = colors.HexColor("#16A34A")
COLOR_NEG = colors.HexColor("#DC2626")
COLOR_WARN = colors.HexColor("#F59E0B")
COLOR_BG = colors.HexColor("#F1F5F9")
COLOR_RULE = colors.HexColor("#CBD5E1")

FONT_TR_PATH = "/Library/Fonts/Arial Unicode.ttf"
FONT_TR = "ArialTR"

# Emoji sentiment sözlüğü (genişletilmiş)
POSITIVE_EMOJIS = {
    "blue_heart", "joy", "gunaydin", "hosgeldin", "hakli", "kopke",
    "pirilpiril", "Emsi ", "Emsi", "muq", "artibir", "gelsarilalim",
    "queen", "iyikivarsin", "doru", "bolsans", "king", "seniyerim",
    "seversin", "muthis", "bende", "smile", "heart", "white_heart",
    "four_leaf_clover", "cherry_blossom", "iloveyou", "ahbe",
    "rolling_on_the_floor_laughing", "agabe", "goodgirl", "tmm",
    "mclogo", "wow", "grin", "pray", "kiralamk", "kiraliceamk",
    "pateteselcin", "sweat_smile", "olabilir", "asko ", "asko",
    "man_dancing", "lol", "got", "flag-tr", "ok_hand", "thumbsup",
    "raised_hands", "100", "sparkles", "fire",
}
NEGATIVE_EMOJIS = {
    "rezalet", "tadimkacti", "agla", "yak", "dustum", "oha",
    "yokbeolm", "yokyav", "ne", "thumbsdown", "angry", "rage",
    "sob", "cry", "disappointed", "pensive", "weary",
}

# Etkinlik tipleri (isim pattern'lerinden)
EVENT_TYPE_PATTERNS = [
    ("Parti & Gece", ["parti", "gece", "balo", "karaoke", "white party", "90'lar", "90’lar",
                        "2000'ler", "2000’ler", "şıkıdım", "olay sensin", "rakı", "rakisi",
                        "drink", "beer", "talks", "bar", "düğün", "dugun", "sünnet", "sunnet",
                        "blue friday", "mavi cumartesi", "ankarakisi"]),
    ("Spor & Açık Hava", ["voleybol", "basketbol", "tenis", "futbol", "halısaha", "halisaha",
                            "bowling", "yüzme", "koşu", "kosu", "koş", "maç", " mac ", "lig maç", "ligi",
                            "yarış", "yaris", "tavla", "buz pateni", "yoga", "motosiklet",
                            "go-kart", "gokart", "go kart", "plaj", "pilates", "egzersiz",
                            "chigong", "meditasyon", "patenine", "patenin", "drift", "vals",
                            "turnuva", "olimpiyat", "valorant", "salla", "sokak çıkarma",
                            "güçlen", "guclen"]),
    ("Film & Sinema", ["film", "sinema", "gösterim", "gosterim", "festival"]),
    ("Müzik & Konser", ["konser", "musiki", "emsiband", "müzik", "muzik", "canlı müzik",
                          "canli muzik", "düzağaç"]),
    ("Şiir & Edebiyat", ["şiir", "siir", "edebiyat", "kitap", "münazara", "munazara",
                            "okuma", "sahaf", "kitap analizi", "kitap mezatı"]),
    ("Tanışma & Kaynaşma", ["tanışma", "tanisma", "kaynaşma", "kaynasma", "hoş geldin",
                                 "hos geldin", "merhaba", "oryantasyon", "yeni arkadaş",
                                 "buluşma", "bulusma", "toplanıyor", "toplaniyor", "kimsin sen",
                                 "arkadaşını al gel", "arkadasini al gel", "tanıyalım",
                                 "ısıtan buluşma", "geri dönenler", "geri donenler",
                                 "aktif olmayanlar", "hamama gidiyor", "birlikte kutlayalım",
                                 "kutlayalim"]),
    ("Sohbet & Talk", ["sohbet", "konuşcaz", "konuscaz", "konuşalım", "konusalim", "coffee",
                          "kahve", "drink&talk", "drink & talk", "talk show", "gel bi şey",
                          "gel bi sey", "derin sohbet", "yan yana", "münazara", "ayazında"]),
    ("Workshop & Eğitim", ["workshop", "eğitim", "egitim", "atölye", "atolye", "pratik",
                              "quiz", "öğreniyor", "ogreniyor", "yapay zeka", "vision board",
                              "bachata öğreniyor"]),
    ("Tiyatro & Standup", ["tiyatro", "standup", "stand up", "stand-up", "improv",
                              "doğaçlama"]),
    ("Piknik & Gezi", ["pikni", "tekne", "gezi", "lezzet turu", "fotoğraf turu",
                           "fotograf turu", "balat", "şirince", "efes", "mangal",
                           "açık hava sinemas", "chill picnic", "picnic",
                           "sergi turu", "lezzet ve sergi", "turu", "kemeralti", "kemeraltı"]),
    ("Yardım & Gönüllü", ["huzurevi", "patili", "hipder", "patileri", "darülaceze",
                              "darulaceze", "yardım", "yardim", "barınak", "barinak", "patiler",
                              "ev yapıyoruz", "ev yapiyoruz"]),
    ("DM & Yayın", ["dm'ler", "dm’ler", "sana ne dm", "sezon finali", "sezon finalı",
                       "özel yayın", "ozel yayin", "musiki pazar", "bir derdim var"]),
    ("Sanat & Yaratıcı", ["drink & draw", "kutu oyun", "tarot", "münazara gecesi", "improv",
                             "yaratıcı", "vision board", "draw", "salon oyunları", "takas"]),
    ("Toplantı & Kurum", ["değerlendirme toplant", "dna toplant", "meclis", "kutlama",
                             "tavsiye", "ekibi", "kurullarımız", "yıl kutlama", "yil kutlama"]),
    ("Kamp & Yıl Sonu", ["kamp", "yıl sonu balosu", "yil sonu balosu", "bayram tatili"]),
    ("Tatil & Şehir Buluşma", ["gidelim mi", "izmir’e", "ankara’ya", "kocaeli kamp",
                                   "antalya"]),
    ("Diğer Sosyal", ["last game", "kulübü buluşması", "kulüp buluş", "moda sahil"]),
]


# Şikayet konuları (genişletilmiş)
COMPLAINT_TOPICS = {
    "Uygulama Hatası / Crash": ["sorun", "hata", "çalışmıyor", "calismiyor", "açılmıyor", "acilmiyor", "donuyor", "bug", "crash"],
    "Bildirim Sorunu": ["bildirim gelmiyor", "bildirim alm", "notification"],
    "Giriş / Login": ["giriş yap", "giris yap", "login", "şifre", "sifre", "sms gelmiyor"],
    "Etkinlik İade / İptal": ["iade", "iptal", "para iade", "geri ödeme"],
    "Bilet Sorunu": ["bilet alamıyor", "bilet alamiyor", "qr kod", "bilet hata"],
    "Mesajlaşma / DM": ["dm gelmiyor", "mesaj gitmiyor", "mesaj iletilmiyor"],
    "Feed / Akış": ["akış", "akis sorunu", "feed", "post görünmüyor", "post gorunmuyor"],
    "Profil / Fotoğraf": ["fotoğraf yükle", "fotograf yukle", "avatar yüklen", "profil yüklen"],
    "Hesap / Üyelik": ["hesap silme", "hesap kapat"],
    "Yavaşlık / Performans": ["yavaş", "yavas", "donuyor", "kasıyor", "kasiyor", "lag"],
    "Ödeme & Fatura": ["ödeme", "odeme", "kredi kart", "fatura", "para çekildi", "para cekildi"],
    "Erişim / Engel": ["banlandım", "banlandim", "engellendim", "erişemiyorum", "erisemiyorum"],
    "Konum / GPS": ["konum", "gps", "yerim görünmüyor", "harita"],
    "Arkadaş / Eşleşme": ["arkadaş eklenmiyor", "arkadas eklenmiyor", "eşleşme", "eslesme"],
    "Reklam / Spam": ["reklam", "spam"],
}

# Pozitif konu kümeleri (en sevilen konular için)
POSITIVE_TOPICS = {
    "Aşk & İlişki": ["aşk", "ask", "sevgili", "crush", "ilişki", "iliski", "kalbim"],
    "Kahkaha & Mizah": ["güldüm", "guldum", "kahkaha", "hahaha", "kjsdkj", "lan", "amk"],
    "Yardımlaşma": ["yardım", "yardim", "destek", "teşekkür", "tesekkur", "sağol", "sagol"],
    "Kedi & Köpek": ["kedi", "köpek", "kopek", "pati", "hayvan", "patili"],
    "Yemek & Kahve": ["yemek", "kahve", "coffee", "lezzet", "tatlı", "tatli", "pasta", "kek"],
    "Müzik & Konser": ["şarkı", "sarki", "müzik", "muzik", "konser", "spotify"],
    "Spor & Hareket": ["spor", "koşu", "kosu", "antrenman", "egzersiz", "yoga", "fitness"],
    "Doğa & Gezi": ["deniz", "doğa", "doga", "orman", "yürüyüş", "yuruyus", "manzara", "gün batımı"],
    "Kitap & Film": ["kitap", "film", "dizi", "izledim", "okudum", "edebiyat"],
    "Kamp & Etkinlik": ["kamp", "etkinlik", "buluşma", "bulusma", "parti", "balo"],
    "Sanat & Yaratıcılık": ["resim", "çizim", "cizim", "fotoğraf", "fotograf", "yaratıcı", "sanat"],
    "Doğum Günü & Kutlama": ["doğum günü", "dogum gunu", "kutlama", "tebrikler", "iyi ki"],
    "Motivasyon": ["motivasyon", "umut", "başaracağız", "basaracagiz", "güzel gün", "iyi ki varsın"],
    "Bayram & Tatil": ["bayram", "tatil", "kurban", "ramazan"],
    "Topluluk & Aidiyet": ["emsi", "topluluk", "aile", "biz", "birlikte"],
}


# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------

def setup_fonts() -> None:
    pdfmetrics.registerFont(TTFont(FONT_TR, FONT_TR_PATH))
    font_manager.fontManager.addfont(FONT_TR_PATH)
    plt.rcParams["font.family"] = "Arial Unicode MS"
    plt.rcParams["axes.unicode_minus"] = False


def open_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def fmt_number(n: int | float) -> str:
    if n is None:
        return "0"
    return f"{int(n):,}".replace(",", ".")


def fmt_pct(n: float, digits=1) -> str:
    return f"%{n:.{digits}f}"


def hex_for(c) -> str:
    return "#" + c.hexval()[2:]


# Emoji karakterlerini temizle (Arial Unicode'da emoji glyph yok)
_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"  # symbols & pictographs, emoticons, ext'd
    "\U0001F600-\U0001F64F"
    "\U0001F680-\U0001F6FF"
    "\U0001F700-\U0001F77F"
    "\U0001F780-\U0001F7FF"
    "\U0001F800-\U0001F8FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA00-\U0001FA6F"
    "\U0001FA70-\U0001FAFF"
    "\U00002600-\U000026FF"  # miscellaneous symbols
    "\U00002700-\U000027BF"  # dingbats
    "\U0001F1E6-\U0001F1FF"  # flags
    "✨✅❌❤️‍⭐⭕"
    "]+",
    flags=re.UNICODE,
)


def strip_emoji(text: str) -> str:
    if not text:
        return ""
    out = _EMOJI_RE.sub("", text)
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out


# ---------------------------------------------------------------------------
# Grafik stil yardımcıları
# ---------------------------------------------------------------------------

def style_axes(ax) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#94A3B8")
    ax.spines["bottom"].set_color("#94A3B8")
    ax.tick_params(colors="#475569", labelsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.3)


def save_fig(fig, name: str, w_in=10, h_in=4.5) -> Path:
    out = FIGURES_DIR / f"{name}.png"
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# Etkinlik tipi sınıflandırma
# ---------------------------------------------------------------------------

def _tr_lower(text: str) -> str:
    # Türkçe i normalize (Python'un .lower() İ -> i + combining dot ekliyor)
    return text.lower().replace("̇", "")


def classify_event(name: str) -> str:
    if not name:
        return "Diğer"
    lower = _tr_lower(name)
    for tipi, patterns in EVENT_TYPE_PATTERNS:
        for p in patterns:
            if _tr_lower(p) in lower:
                return tipi
    return "Diğer"


# ---------------------------------------------------------------------------
# Veri çekiş katmanı
# ---------------------------------------------------------------------------

def fetch_all(conn):
    cur = conn.cursor()
    data = {}

    data["overview"] = dict(cur.execute("""
        SELECT COUNT(*) AS posts, COUNT(DISTINCT user_id) AS users,
               COUNT(DISTINCT source_channel_id) AS channels,
               SUM(emoji_total) AS reactions,
               MIN(create_date) AS first_date, MAX(create_date) AS last_date
        FROM raw_posts
    """).fetchone())

    data["events_total"] = cur.execute("SELECT COUNT(*) FROM hub_event").fetchone()[0]

    data["cities"] = [dict(r) for r in cur.execute("SELECT * FROM v_city_posts").fetchall()]

    data["monthly"] = [dict(r) for r in cur.execute("""
        SELECT substr(post_day,1,7) AS month,
               SUM(post_count) AS posts,
               SUM(unique_users) AS users_sum
        FROM v_daily_posts GROUP BY month ORDER BY month
    """).fetchall()]

    data["daily"] = [dict(r) for r in cur.execute("""
        SELECT post_day, post_count, unique_users, active_channels
        FROM v_daily_posts ORDER BY post_day
    """).fetchall()]

    # Sentiment monthly
    pos_keys = ",".join(f"'{e}'" for e in POSITIVE_EMOJIS)
    neg_keys = ",".join(f"'{e}'" for e in NEGATIVE_EMOJIS)
    data["sentiment_monthly"] = [dict(r) for r in cur.execute(f"""
        SELECT substr(p.create_date,1,7) AS month,
               SUM(CASE WHEN pe.emoji_key IN ({pos_keys}) THEN pe.count ELSE 0 END) AS pos,
               SUM(CASE WHEN pe.emoji_key IN ({neg_keys}) THEN pe.count ELSE 0 END) AS neg
        FROM raw_posts p JOIN post_emojis pe ON pe.post_id = p.post_id
        GROUP BY month ORDER BY month
    """).fetchall()]

    # Hour × Day heatmap
    data["hour_day"] = [dict(r) for r in cur.execute("""
        SELECT CAST(strftime('%w', create_date) AS INT) AS dow,
               CAST(strftime('%H', create_date) AS INT) AS hour,
               COUNT(*) AS n
        FROM raw_posts WHERE create_date IS NOT NULL
        GROUP BY dow, hour
    """).fetchall()]

    # User engagement
    data["users"] = [dict(r) for r in cur.execute("""
        SELECT username, post_count, channels_used, emoji_total, first_post_at, last_post_at
        FROM v_user_post_counts ORDER BY post_count DESC
    """).fetchall()]

    # Most mentioned users
    data["top_mentioned"] = [dict(r) for r in cur.execute("""
        SELECT username, COUNT(*) AS mentions
        FROM post_user_mentions
        WHERE username IS NOT NULL
        GROUP BY user_id, username
        ORDER BY mentions DESC LIMIT 25
    """).fetchall()]

    # Top channels
    data["channels"] = [dict(r) for r in cur.execute("""
        SELECT * FROM v_channel_post_counts LIMIT 30
    """).fetchall()]

    # Channel sentiment
    data["channel_sentiment"] = [dict(r) for r in cur.execute(f"""
        SELECT p.source_channel_name AS channel_name,
               COUNT(*) AS post_count,
               SUM(CASE WHEN pe.emoji_key IN ({pos_keys}) THEN pe.count ELSE 0 END) AS pos,
               SUM(CASE WHEN pe.emoji_key IN ({neg_keys}) THEN pe.count ELSE 0 END) AS neg
        FROM raw_posts p
        JOIN post_emojis pe ON pe.post_id = p.post_id
        WHERE p.source_channel_name IS NOT NULL
        GROUP BY p.source_channel_id, p.source_channel_name
        HAVING post_count >= 200
        ORDER BY post_count DESC
    """).fetchall()]

    # Events with city and name
    data["events"] = [dict(r) for r in cur.execute("""
        SELECT name, city_name, event_date, channel_id
        FROM sat_event_details
    """).fetchall()]

    # Event mentions
    data["event_mentions"] = [dict(r) for r in cur.execute("""
        SELECT pem.event_id, pem.name AS event_name, COUNT(*) AS mention_count,
               SUM(rp.emoji_total) AS reactions_sum
        FROM post_event_mentions pem
        JOIN raw_posts rp ON rp.post_id = pem.post_id
        WHERE pem.name IS NOT NULL
        GROUP BY pem.event_id, pem.name
        ORDER BY mention_count DESC LIMIT 50
    """).fetchall()]

    # Event sentiment (positive/negative per event)
    data["event_sentiment"] = [dict(r) for r in cur.execute(f"""
        SELECT pem.name AS name,
               COUNT(DISTINCT pem.post_id) AS mention_count,
               SUM(CASE WHEN pe.emoji_key IN ({pos_keys}) THEN pe.count ELSE 0 END) AS pos,
               SUM(CASE WHEN pe.emoji_key IN ({neg_keys}) THEN pe.count ELSE 0 END) AS neg
        FROM post_event_mentions pem
        JOIN post_emojis pe ON pe.post_id = pem.post_id
        WHERE pem.name IS NOT NULL
        GROUP BY pem.event_id, pem.name
        HAVING mention_count >= 3
        ORDER BY pos DESC LIMIT 50
    """).fetchall()]

    # Viral posts
    data["viral"] = [dict(r) for r in cur.execute("""
        SELECT post_id, create_date, channel_name, username, emoji_total, substr(content,1,200) AS content
        FROM v_posts_flat
        WHERE content IS NOT NULL AND content != ''
        ORDER BY emoji_total DESC LIMIT 12
    """).fetchall()]

    # Reply stats
    data["reply_stats"] = dict(cur.execute("""
        SELECT
            SUM(CASE WHEN reply_to_post_id IS NULL THEN 1 ELSE 0 END) AS roots,
            SUM(CASE WHEN reply_to_post_id IS NOT NULL THEN 1 ELSE 0 END) AS replies
        FROM raw_posts
    """).fetchone())

    # Most replied posts
    data["most_replied"] = [dict(r) for r in cur.execute("""
        SELECT r.reply_to_post_id AS parent_id, COUNT(*) AS replies,
               (SELECT substr(content,1,140) FROM raw_posts WHERE post_id = r.reply_to_post_id) AS content,
               (SELECT username FROM raw_posts WHERE post_id = r.reply_to_post_id) AS username,
               (SELECT source_channel_name FROM raw_posts WHERE post_id = r.reply_to_post_id) AS channel_name
        FROM raw_posts r
        WHERE r.reply_to_post_id IS NOT NULL
        GROUP BY r.reply_to_post_id
        ORDER BY replies DESC LIMIT 10
    """).fetchall()]

    # Daily sentiment for happiest/saddest days
    data["daily_sentiment"] = [dict(r) for r in cur.execute(f"""
        SELECT substr(p.create_date, 1, 10) AS day,
               COUNT(DISTINCT p.post_id) AS posts,
               SUM(CASE WHEN pe.emoji_key IN ({pos_keys}) THEN pe.count ELSE 0 END) AS pos,
               SUM(CASE WHEN pe.emoji_key IN ({neg_keys}) THEN pe.count ELSE 0 END) AS neg
        FROM raw_posts p JOIN post_emojis pe ON pe.post_id = p.post_id
        GROUP BY day HAVING (pos + neg) >= 200 ORDER BY day
    """).fetchall()]

    return data


def fetch_topic_counts(conn, topics_dict):
    cur = conn.cursor()
    results = []
    for topic, keywords in topics_dict.items():
        like_clauses = " OR ".join(["lower(content) LIKE ?" for _ in keywords])
        params = [f"%{k.lower()}%" for k in keywords]
        row = cur.execute(
            f"SELECT COUNT(*) AS c, SUM(emoji_total) AS r FROM v_posts_flat WHERE {like_clauses}",
            params,
        ).fetchone()
        results.append((topic, row["c"], row["r"] or 0))
    return results


# ---------------------------------------------------------------------------
# Stiller
# ---------------------------------------------------------------------------

def build_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="TR_Cover", parent=styles["Title"],
        fontName=FONT_TR, fontSize=30, leading=34,
        textColor=COLOR_INK, spaceAfter=2, alignment=1,
    ))
    styles.add(ParagraphStyle(
        name="TR_CoverSub", parent=styles["Normal"],
        fontName=FONT_TR, fontSize=13, leading=17,
        textColor=COLOR_MUTED, spaceAfter=18, alignment=1,
    ))
    styles.add(ParagraphStyle(
        name="TR_H1", parent=styles["Heading1"],
        fontName=FONT_TR, fontSize=20, leading=24,
        textColor=COLOR_ACCENT, spaceBefore=18, spaceAfter=10,
    ))
    styles.add(ParagraphStyle(
        name="TR_H2", parent=styles["Heading2"],
        fontName=FONT_TR, fontSize=14, leading=18,
        textColor=COLOR_INK, spaceBefore=14, spaceAfter=6,
    ))
    styles.add(ParagraphStyle(
        name="TR_H3", parent=styles["Heading3"],
        fontName=FONT_TR, fontSize=11.5, leading=15,
        textColor=COLOR_ACCENT_2, spaceBefore=8, spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        name="TR_Body", parent=styles["Normal"],
        fontName=FONT_TR, fontSize=10.5, leading=15, textColor=COLOR_INK,
    ))
    styles.add(ParagraphStyle(
        name="TR_Body_Sm", parent=styles["Normal"],
        fontName=FONT_TR, fontSize=9.5, leading=13, textColor=COLOR_INK,
    ))
    styles.add(ParagraphStyle(
        name="TR_Muted", parent=styles["Normal"],
        fontName=FONT_TR, fontSize=9, leading=13, textColor=COLOR_MUTED,
    ))
    styles.add(ParagraphStyle(
        name="TR_Caption", parent=styles["Normal"],
        fontName=FONT_TR, fontSize=8.5, leading=11, textColor=COLOR_MUTED,
        spaceBefore=4, spaceAfter=10, alignment=1,
    ))
    styles.add(ParagraphStyle(
        name="TR_Quote", parent=styles["Normal"],
        fontName=FONT_TR, fontSize=10, leading=14, textColor=COLOR_INK,
        leftIndent=10, rightIndent=10, borderColor=COLOR_RULE,
        borderWidth=0, backColor=COLOR_BG, borderPadding=8, spaceBefore=4, spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        name="TR_TocItem", parent=styles["Normal"],
        fontName=FONT_TR, fontSize=11, leading=18, textColor=COLOR_INK,
    ))
    return styles


# ---------------------------------------------------------------------------
# UI bileşenleri
# ---------------------------------------------------------------------------

def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont(FONT_TR, 8)
    canvas.setFillColor(COLOR_MUTED)
    canvas.setStrokeColor(COLOR_RULE)
    canvas.setLineWidth(0.5)
    canvas.line(doc.leftMargin, A4[1] - 1.4 * cm, A4[0] - doc.rightMargin, A4[1] - 1.4 * cm)
    canvas.drawString(doc.leftMargin, A4[1] - 1.1 * cm, "EMSI Data Vault • Topluluk Sağlığı Raporu")
    canvas.drawRightString(A4[0] - doc.rightMargin, A4[1] - 1.1 * cm, datetime.now().strftime("%d.%m.%Y"))
    canvas.line(doc.leftMargin, 1.5 * cm, A4[0] - doc.rightMargin, 1.5 * cm)
    canvas.drawString(doc.leftMargin, 1.1 * cm, f"Sayfa {doc.page}")
    canvas.drawRightString(A4[0] - doc.rightMargin, 1.1 * cm, "Veri kaynağı: emsi_posts_vault.sqlite")
    canvas.restoreState()


def metric_card(label, value, sub=None, color=COLOR_ACCENT, width=4.25 * cm, value_size=18):
    hex_color = hex_for(color)
    sub_html = f'<br/><font color="#475569" size="8">{sub}</font>' if sub else ""
    value_p = Paragraph(
        f'<font color="{hex_color}" size="{value_size}"><b>{value}</b></font>{sub_html}',
        ParagraphStyle("", fontName=FONT_TR),
    )
    label_p = Paragraph(
        f'<font color="#475569" size="9">{label}</font>',
        ParagraphStyle("", fontName=FONT_TR),
    )
    tbl = Table([[value_p], [label_p]], colWidths=[width])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), COLOR_BG),
        ("BOX", (0, 0), (-1, -1), 0.5, COLOR_RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return tbl


def section_rule(width=18 * cm):
    tbl = Table([[""]], colWidths=[width], rowHeights=[1])
    tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), COLOR_RULE)]))
    return tbl


def styled_table(rows, header_color=COLOR_ACCENT, col_widths=None, align_right=None,
                 wrap_first_col=False, font_size=10):
    if align_right is None:
        align_right = [1]
    tbl = Table(rows, colWidths=col_widths)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), header_color),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), FONT_TR),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_BG]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, COLOR_RULE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    for col in align_right:
        style.append(("ALIGN", (col, 1), (col, -1), "RIGHT"))
    tbl.setStyle(TableStyle(style))
    return tbl


# ---------------------------------------------------------------------------
# Grafikler
# ---------------------------------------------------------------------------

def chart_monthly_activity(monthly):
    months = [m["month"] for m in monthly]
    posts = [m["posts"] for m in monthly]
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.fill_between(range(len(months)), posts, color="#2563EB", alpha=0.18)
    ax.plot(range(len(months)), posts, color="#2563EB", linewidth=2.2, marker="o", markersize=5)
    for i, v in enumerate(posts):
        if v == max(posts) or v == min(posts):
            ax.annotate(fmt_number(v), (i, v), textcoords="offset points", xytext=(0, 8),
                        ha="center", fontsize=8, color="#0F172A", fontweight="bold")
    ax.set_xticks(range(len(months)))
    ax.set_xticklabels(months, rotation=45, ha="right", fontsize=8)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: fmt_number(x)))
    ax.set_title("Aylık Post Hacmi", fontsize=12, fontweight="bold", color="#0F172A")
    style_axes(ax)
    plt.tight_layout()
    return save_fig(fig, "monthly_activity")


def chart_city_overview(cities):
    cities_sorted = sorted(cities, key=lambda r: r["post_count"], reverse=True)
    labels = [c["city_bucket"] for c in cities_sorted]
    posts = [c["post_count"] for c in cities_sorted]
    users = [c["unique_users"] for c in cities_sorted]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.2))

    bars1 = ax1.bar(labels, posts, color="#2563EB", width=0.65)
    ax1.set_title("Şehir × Post", fontsize=12, fontweight="bold", color="#0F172A")
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: fmt_number(x)))
    style_axes(ax1)
    for t in ax1.get_xticklabels():
        t.set_rotation(25); t.set_ha("right")
    for b, v in zip(bars1, posts):
        ax1.text(b.get_x()+b.get_width()/2, b.get_height(), fmt_number(v), ha="center", va="bottom", fontsize=7.5)

    bars2 = ax2.bar(labels, users, color="#16A34A", width=0.65)
    ax2.set_title("Şehir × Tekil Kullanıcı", fontsize=12, fontweight="bold", color="#0F172A")
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: fmt_number(x)))
    style_axes(ax2)
    for t in ax2.get_xticklabels():
        t.set_rotation(25); t.set_ha("right")
    for b, v in zip(bars2, users):
        ax2.text(b.get_x()+b.get_width()/2, b.get_height(), fmt_number(v), ha="center", va="bottom", fontsize=7.5)

    plt.tight_layout()
    return save_fig(fig, "city_overview")


def chart_sentiment_monthly(monthly):
    months = [r["month"] for r in monthly]
    pos = [r["pos"] or 0 for r in monthly]
    neg = [r["neg"] or 0 for r in monthly]
    ratios = []
    for p, n in zip(pos, neg):
        total = p + n
        ratios.append(100 * p / total if total else 0)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 5.8), gridspec_kw={"height_ratios": [3, 2]})
    w = 0.4
    x = range(len(months))
    ax1.bar([i - w / 2 for i in x], pos, width=w, color="#16A34A", label="Pozitif tepki")
    ax1.bar([i + w / 2 for i in x], neg, width=w, color="#DC2626", label="Negatif tepki")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(months, rotation=45, ha="right", fontsize=8)
    ax1.set_title("Aylık Pozitif vs Negatif Tepki", fontsize=12, fontweight="bold", color="#0F172A")
    ax1.legend(frameon=False, fontsize=9)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: fmt_number(x)))
    style_axes(ax1)

    ax2.plot(months, ratios, marker="o", color="#2563EB", linewidth=2)
    ax2.fill_between(range(len(months)), ratios, alpha=0.12, color="#2563EB")
    ax2.set_xticks(list(x))
    ax2.set_xticklabels(months, rotation=45, ha="right", fontsize=8)
    ax2.set_title("Mutluluk Skoru (%) — pozitif / (pozitif+negatif)", fontsize=12, fontweight="bold", color="#0F172A")
    ax2.set_ylim(80, 102)
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}%"))
    style_axes(ax2)
    plt.tight_layout()
    return save_fig(fig, "sentiment_monthly")


def chart_hour_day_heatmap(hour_day):
    days_tr = ["Pazar", "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi"]
    grid = [[0] * 24 for _ in range(7)]
    for r in hour_day:
        grid[r["dow"]][r["hour"]] = r["n"]

    # Pazartesiden başlat (1..6,0)
    order = [1, 2, 3, 4, 5, 6, 0]
    matrix = [grid[i] for i in order]
    labels = [days_tr[i] for i in order]

    fig, ax = plt.subplots(figsize=(10, 3.6))
    cmap = LinearSegmentedColormap.from_list("emsi_heat", ["#F1F5F9", "#BFDBFE", "#2563EB", "#1E40AF"])
    im = ax.imshow(matrix, cmap=cmap, aspect="auto")
    ax.set_yticks(range(7))
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xticks(range(24))
    ax.set_xticklabels([f"{h:02d}" for h in range(24)], fontsize=8)
    ax.set_xlabel("Saat", fontsize=9)
    ax.set_title("Saat × Gün Aktivite Isı Haritası (post sayısı)", fontsize=12, fontweight="bold", color="#0F172A")
    # max etiket
    flat = [(i, j, v) for i, row in enumerate(matrix) for j, v in enumerate(row)]
    flat.sort(key=lambda x: x[2], reverse=True)
    for i, j, v in flat[:5]:
        ax.text(j, i, fmt_number(v), ha="center", va="center", fontsize=7,
                color="white", fontweight="bold")
    cbar = plt.colorbar(im, ax=ax, fraction=0.02, pad=0.02)
    cbar.ax.tick_params(labelsize=8)
    plt.tight_layout()
    return save_fig(fig, "hour_day_heatmap")


def chart_engagement_pyramid(users):
    buckets = [("1 post", 1, 1), ("2-5", 2, 5), ("6-20", 6, 20), ("21-100", 21, 100),
               ("101-500", 101, 500), ("501-2000", 501, 2000), ("2000+", 2001, 999999)]
    counts = []
    for label, lo, hi in buckets:
        n = sum(1 for u in users if u["post_count"] and lo <= u["post_count"] <= hi)
        counts.append((label, n))
    labels = [c[0] for c in counts]
    values = [c[1] for c in counts]

    fig, ax = plt.subplots(figsize=(10, 3.8))
    palette = ["#CBD5E1", "#94A3B8", "#60A5FA", "#3B82F6", "#2563EB", "#1D4ED8", "#1E3A8A"]
    bars = ax.barh(labels, values, color=palette)
    ax.set_title("Kullanıcı Engagement Piramidi (post sayısına göre)", fontsize=12, fontweight="bold", color="#0F172A")
    for b, v in zip(bars, values):
        ax.text(b.get_width() + max(values)*0.01, b.get_y()+b.get_height()/2, fmt_number(v),
                va="center", fontsize=9, color="#0F172A")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: fmt_number(x)))
    style_axes(ax)
    plt.tight_layout()
    return save_fig(fig, "engagement_pyramid")


def chart_username_tiers(users):
    def tier(u):
        n = u["username"] or ""
        if n.startswith("🏕️") or "🏕" in n[:3]:
            return "Kamp"
        if "⭐" in n:
            return "Yıldız"
        if "✨" in n:
            return "Parıltı"
        if "💎" in n:
            return "Elmas"
        if "💙" in n:
            return "Kalp"
        if n.startswith("Deleted"):
            return "Silinmiş"
        return "Düz isim"

    user_counts = Counter()
    post_counts = Counter()
    react_counts = Counter()
    for u in users:
        t = tier(u)
        user_counts[t] += 1
        post_counts[t] += u["post_count"] or 0
        react_counts[t] += u["emoji_total"] or 0

    order = ["Kamp", "Yıldız", "Parıltı", "Elmas", "Kalp", "Düz isim", "Silinmiş"]
    order = [t for t in order if user_counts.get(t, 0) > 0]

    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6))
    metrics = [("Kullanıcı sayısı", user_counts, "#2563EB"),
               ("Toplam post", post_counts, "#16A34A"),
               ("Toplam tepki", react_counts, "#DC2626")]
    for ax, (title, data, color) in zip(axes, metrics):
        vals = [data[t] for t in order]
        bars = ax.bar(order, vals, color=color)
        ax.set_title(title, fontsize=11, fontweight="bold", color="#0F172A")
        for t in ax.get_xticklabels():
            t.set_rotation(35); t.set_ha("right")
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: fmt_number(x)))
        style_axes(ax)
        for b, v in zip(bars, vals):
            ax.text(b.get_x()+b.get_width()/2, b.get_height(), fmt_number(v),
                    ha="center", va="bottom", fontsize=7)
    plt.tight_layout()
    return save_fig(fig, "username_tiers")


def chart_event_types(events):
    type_counts = Counter()
    for e in events:
        t = classify_event(e["name"])
        type_counts[t] += 1
    items = type_counts.most_common()
    labels = [i[0] for i in items][::-1]
    values = [i[1] for i in items][::-1]
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(labels, values, color="#7C3AED")
    ax.set_title("Etkinlik Tipleri Dağılımı (170 etkinlik)", fontsize=12, fontweight="bold", color="#0F172A")
    for b, v in zip(bars, values):
        ax.text(b.get_width()+0.5, b.get_y()+b.get_height()/2, str(v),
                va="center", fontsize=9, color="#0F172A")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x)}"))
    style_axes(ax)
    plt.tight_layout()
    return save_fig(fig, "event_types")


def chart_city_event_heatmap(events):
    city_type = defaultdict(lambda: defaultdict(int))
    types_seen = set()
    cities_seen = set()
    for e in events:
        city = e["city_name"] or "Bilinmiyor"
        t = classify_event(e["name"])
        city_type[city][t] += 1
        types_seen.add(t)
        cities_seen.add(city)
    cities = sorted(cities_seen, key=lambda c: -sum(city_type[c].values()))
    types_order = sorted(types_seen, key=lambda t: -sum(city_type[c][t] for c in cities))

    matrix = [[city_type[c][t] for c in cities] for t in types_order]
    fig, ax = plt.subplots(figsize=(10, 0.45 * len(types_order) + 1.2))
    cmap = LinearSegmentedColormap.from_list("emsi_heat2", ["#F1F5F9", "#DDD6FE", "#7C3AED", "#4C1D95"])
    im = ax.imshow(matrix, cmap=cmap, aspect="auto")
    ax.set_yticks(range(len(types_order)))
    ax.set_yticklabels(types_order, fontsize=9)
    ax.set_xticks(range(len(cities)))
    ax.set_xticklabels(cities, fontsize=9, rotation=20, ha="right")
    ax.set_title("Şehir × Etkinlik Tipi (etkinlik sayısı)", fontsize=12, fontweight="bold", color="#0F172A")
    for i, row in enumerate(matrix):
        for j, v in enumerate(row):
            if v > 0:
                color = "white" if v > max(max(r) for r in matrix) * 0.5 else "#0F172A"
                ax.text(j, i, str(v), ha="center", va="center", fontsize=8, color=color, fontweight="bold")
    plt.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    plt.tight_layout()
    return save_fig(fig, "city_event_heatmap")


def chart_event_calendar(events):
    monthly = Counter()
    for e in events:
        d = e.get("event_date") or ""
        if len(d) >= 7:
            monthly[d[:7]] += 1
    months = sorted(monthly.keys())
    values = [monthly[m] for m in months]
    fig, ax = plt.subplots(figsize=(10, 3.4))
    ax.bar(months, values, color="#16A34A")
    ax.set_title("Etkinlik Takvimi — Aylık Etkinlik Sayısı", fontsize=12, fontweight="bold", color="#0F172A")
    for t in ax.get_xticklabels():
        t.set_rotation(45); t.set_ha("right")
    ax.tick_params(labelsize=8)
    for i, v in enumerate(values):
        ax.text(i, v, str(v), ha="center", va="bottom", fontsize=7.5, color="#0F172A")
    style_axes(ax)
    plt.tight_layout()
    return save_fig(fig, "event_calendar")


def chart_topic_compare(positive, complaint):
    pos_top = positive[:10][::-1]
    neg_top = complaint[:10][::-1]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5))
    bars1 = ax1.barh([t[0] for t in pos_top], [t[1] for t in pos_top], color="#16A34A")
    ax1.set_title("En Sevilen 10 Konu", fontsize=12, fontweight="bold", color="#0F172A")
    for b, v in zip(bars1, [t[1] for t in pos_top]):
        ax1.text(b.get_width(), b.get_y()+b.get_height()/2, " " + fmt_number(v),
                 va="center", fontsize=8.5, color="#0F172A")
    ax1.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: fmt_number(x)))
    style_axes(ax1)

    bars2 = ax2.barh([t[0] for t in neg_top], [t[1] for t in neg_top], color="#DC2626")
    ax2.set_title("En Çok Şikayet Edilen 10 Konu", fontsize=12, fontweight="bold", color="#0F172A")
    for b, v in zip(bars2, [t[1] for t in neg_top]):
        ax2.text(b.get_width(), b.get_y()+b.get_height()/2, " " + fmt_number(v),
                 va="center", fontsize=8.5, color="#0F172A")
    ax2.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: fmt_number(x)))
    style_axes(ax2)
    plt.tight_layout()
    return save_fig(fig, "topic_compare")


def chart_cohort(users):
    cohort = Counter()
    for u in users:
        d = u["first_post_at"] or ""
        if len(d) >= 7:
            cohort[d[:7]] += 1
    months = sorted(cohort.keys())
    values = [cohort[m] for m in months]
    fig, ax = plt.subplots(figsize=(10, 3.4))
    ax.bar(months, values, color="#F59E0B")
    for i, v in enumerate(values):
        ax.text(i, v, str(v), ha="center", va="bottom", fontsize=7.5, color="#0F172A")
    for t in ax.get_xticklabels():
        t.set_rotation(45); t.set_ha("right")
    ax.tick_params(labelsize=8)
    ax.set_title("Cohort Analizi — Aylık Yeni Kullanıcı (ilk post ayı)", fontsize=12, fontweight="bold", color="#0F172A")
    style_axes(ax)
    plt.tight_layout()
    return save_fig(fig, "cohort")


def chart_happy_sad_days(daily_sentiment):
    rows = [(d["day"], d["pos"], d["neg"], 100 * d["pos"] / max(d["pos"]+d["neg"], 1)) for d in daily_sentiment]
    happiest = sorted(rows, key=lambda r: -r[3])[:5]
    saddest = sorted(rows, key=lambda r: r[3])[:5]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 3.6))
    h_days = [r[0] for r in happiest][::-1]
    h_scores = [r[3] for r in happiest][::-1]
    bars1 = ax1.barh(h_days, h_scores, color="#16A34A")
    ax1.set_xlim(95, 100.5)
    ax1.set_title("En Yüksek Mutluluk Skorlu 5 Gün", fontsize=11, fontweight="bold", color="#0F172A")
    for b, v in zip(bars1, h_scores):
        ax1.text(b.get_width(), b.get_y()+b.get_height()/2, f"  %{v:.2f}", va="center", fontsize=9, color="#0F172A")
    style_axes(ax1)
    ax1.tick_params(axis='y', labelsize=8)

    s_days = [r[0] for r in saddest][::-1]
    s_scores = [r[3] for r in saddest][::-1]
    bars2 = ax2.barh(s_days, s_scores, color="#DC2626")
    ax2.set_xlim(min(s_scores) - 5, 100)
    ax2.set_title("En Düşük Mutluluk Skorlu 5 Gün", fontsize=11, fontweight="bold", color="#0F172A")
    for b, v in zip(bars2, s_scores):
        ax2.text(b.get_width(), b.get_y()+b.get_height()/2, f"  %{v:.2f}", va="center", fontsize=9, color="#0F172A")
    style_axes(ax2)
    ax2.tick_params(axis='y', labelsize=8)
    plt.tight_layout()
    return save_fig(fig, "happy_sad_days")


def chart_event_satisfaction(event_sentiment):
    rows = []
    for e in event_sentiment:
        total = (e["pos"] or 0) + (e["neg"] or 0)
        if total < 10:
            continue
        score = 100 * (e["pos"] or 0) / total
        rows.append((strip_emoji(e["name"]) or "(isimsiz)", e["pos"], e["neg"], score, e["mention_count"]))
    rows.sort(key=lambda r: (-r[1], -r[3]))
    top = rows[:15][::-1]
    labels = [r[0][:50] + ("…" if len(r[0]) > 50 else "") for r in top]
    values = [r[1] for r in top]
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(labels, values, color="#16A34A")
    ax.set_title("En Çok Pozitif Tepki Alan 15 Etkinlik", fontsize=12, fontweight="bold", color="#0F172A")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: fmt_number(x)))
    style_axes(ax)
    ax.tick_params(axis='y', labelsize=8.5)
    for b, v in zip(bars, values):
        ax.text(b.get_width(), b.get_y()+b.get_height()/2, "  " + fmt_number(v),
                va="center", fontsize=8.5, color="#0F172A")
    plt.tight_layout()
    return save_fig(fig, "event_satisfaction")


def chart_channel_sentiment(channel_sent):
    rows = []
    for c in channel_sent:
        total = (c["pos"] or 0) + (c["neg"] or 0)
        if total < 100:
            continue
        score = 100 * (c["pos"] or 0) / total
        rows.append((strip_emoji(c["channel_name"]) or "(isimsiz)", score, c["pos"], c["neg"], c["post_count"]))
    rows.sort(key=lambda r: -r[1])
    top = rows[:8]
    bot = rows[-8:]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    labels1 = [r[0][:30] for r in top][::-1]
    scores1 = [r[1] for r in top][::-1]
    bars1 = axes[0].barh(labels1, scores1, color="#16A34A")
    axes[0].set_xlim(min(scores1) - 1, 100.5)
    axes[0].set_title("En Pozitif Vibe 8 Kanal", fontsize=11, fontweight="bold", color="#0F172A")
    for b, v in zip(bars1, scores1):
        axes[0].text(b.get_width(), b.get_y()+b.get_height()/2, f"  %{v:.1f}", va="center", fontsize=8.5)
    axes[0].tick_params(axis='y', labelsize=8.5)
    style_axes(axes[0])

    labels2 = [r[0][:30] for r in bot][::-1]
    scores2 = [r[1] for r in bot][::-1]
    bars2 = axes[1].barh(labels2, scores2, color="#F59E0B")
    axes[1].set_xlim(min(scores2) - 2, 100.5)
    axes[1].set_title("En Düşük Pozitif Skor 8 Kanal", fontsize=11, fontweight="bold", color="#0F172A")
    for b, v in zip(bars2, scores2):
        axes[1].text(b.get_width(), b.get_y()+b.get_height()/2, f"  %{v:.1f}", va="center", fontsize=8.5)
    axes[1].tick_params(axis='y', labelsize=8.5)
    style_axes(axes[1])
    plt.tight_layout()
    return save_fig(fig, "channel_sentiment")


def chart_seasonal(monthly):
    by_year_month = defaultdict(dict)
    for m in monthly:
        y, mm = m["month"].split("-")
        by_year_month[y][int(mm)] = m["posts"]
    fig, ax = plt.subplots(figsize=(10, 3.6))
    palette = {"2024": "#94A3B8", "2025": "#2563EB", "2026": "#DC2626"}
    for y in sorted(by_year_month.keys()):
        months_x = list(range(1, 13))
        values = [by_year_month[y].get(i, None) for i in months_x]
        ax.plot(months_x, values, marker="o", color=palette.get(y, "#7C3AED"),
                linewidth=2, label=f"{y}")
    ax.set_xticks(list(range(1, 13)))
    ax.set_xticklabels(["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"], fontsize=9)
    ax.set_title("Sezonsallık — Yıllar arası aylık karşılaştırma", fontsize=12, fontweight="bold", color="#0F172A")
    ax.legend(frameon=False)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: fmt_number(x)))
    style_axes(ax)
    plt.tight_layout()
    return save_fig(fig, "seasonal")


# ---------------------------------------------------------------------------
# Bölüm bileşenleri (PDF)
# ---------------------------------------------------------------------------

def section_title(text, styles):
    return Paragraph(text, styles["TR_H1"])


def section_intro(text, styles):
    return Paragraph(text, styles["TR_Body"])


def kpi_row(items):
    return Table([items], colWidths=[4.5 * cm] * len(items),
                 style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("LEFTPADDING", (0, 0), (-1, -1), 2),
                                   ("RIGHTPADDING", (0, 0), (-1, -1), 2)]))


def build_pdf():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    setup_fonts()

    conn = open_db()
    data = fetch_all(conn)
    complaint = fetch_topic_counts(conn, COMPLAINT_TOPICS)
    positive = fetch_topic_counts(conn, POSITIVE_TOPICS)
    conn.close()

    # Calculations
    overview = data["overview"]
    total_pos = sum((r["pos"] or 0) for r in data["sentiment_monthly"])
    total_neg = sum((r["neg"] or 0) for r in data["sentiment_monthly"])
    overall_happiness = 100 * total_pos / max(total_pos + total_neg, 1)

    # Charts
    f_monthly = chart_monthly_activity(data["monthly"])
    f_cities = chart_city_overview(data["cities"])
    f_sentiment = chart_sentiment_monthly(data["sentiment_monthly"])
    f_heatmap = chart_hour_day_heatmap(data["hour_day"])
    f_pyramid = chart_engagement_pyramid(data["users"])
    f_tiers = chart_username_tiers(data["users"])
    f_event_types = chart_event_types(data["events"])
    f_city_event = chart_city_event_heatmap(data["events"])
    f_event_cal = chart_event_calendar(data["events"])
    f_event_sat = chart_event_satisfaction(data["event_sentiment"])
    f_topics = chart_topic_compare(sorted(positive, key=lambda x: -x[1]),
                                    sorted(complaint, key=lambda x: -x[1]))
    f_channel_sent = chart_channel_sentiment(data["channel_sentiment"])
    f_cohort = chart_cohort(data["users"])
    f_happy_sad = chart_happy_sad_days(data["daily_sentiment"])
    f_seasonal = chart_seasonal(data["monthly"])

    styles = build_styles()
    doc = SimpleDocTemplate(
        str(OUTPUT_PDF), pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2.2 * cm, bottomMargin=2 * cm,
        title="EMSI Topluluk Sağlığı Raporu",
        author="EMSI Data Vault",
    )
    story = []

    # ====== KAPAK ======
    story.append(Spacer(1, 3 * cm))
    story.append(Paragraph("EMSI Topluluk Sağlığı Raporu", styles["TR_Cover"]))
    story.append(Paragraph("Tam Sürüm • 22 Bölüm • 166.709 Postun Hikayesi", styles["TR_CoverSub"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(section_rule())
    story.append(Spacer(1, 0.6 * cm))

    period = f"{overview['first_date'][:10]} → {overview['last_date'][:10]}"
    story.append(Paragraph(f"<b>Veri dönemi:</b> {period} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Üretildi:</b> {datetime.now().strftime('%d.%m.%Y %H:%M')}", styles["TR_Body"]))
    story.append(Spacer(1, 0.5 * cm))

    card_w = 4.25 * cm
    cards = [
        metric_card("Toplam post", fmt_number(overview["posts"]), color=COLOR_ACCENT, width=card_w),
        metric_card("Tekil kullanıcı", fmt_number(overview["users"]), color=COLOR_POS, width=card_w),
        metric_card("Aktif kanal", fmt_number(overview["channels"]), color=COLOR_INK, width=card_w),
        metric_card("Toplam tepki", fmt_number(overview["reactions"] or 0), color=COLOR_NEG, width=card_w),
    ]
    story.append(Table([cards], colWidths=[card_w] * 4, style=TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
    ])))
    story.append(Spacer(1, 0.5 * cm))
    cards2 = [
        metric_card("Mutluluk skoru", fmt_pct(overall_happiness, 2), color=COLOR_POS, width=card_w),
        metric_card("Kayıtlı etkinlik", fmt_number(data["events_total"]), color=COLOR_ACCENT_2, width=card_w),
        metric_card("Reply oranı", fmt_pct(100 * data["reply_stats"]["replies"] / max(overview["posts"], 1)), color=COLOR_WARN, width=card_w),
        metric_card("Süper kullanıcı", fmt_number(sum(1 for u in data["users"] if u["post_count"] >= 500)),
                    sub=">= 500 post", color=COLOR_ACCENT, width=card_w),
    ]
    story.append(Table([cards2], colWidths=[card_w] * 4, style=TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
    ])))

    story.append(Spacer(1, 1 * cm))
    intro = (
        "Bu rapor EMSI Data Vault üzerinden çıkartılan 22 bölümlük geniş kapsamlı bir topluluk analizidir. "
        "Ham post verisi üzerinde otomatik kategorize edilmiş etkinlik tipleri, emoji tabanlı sentiment "
        "skoru, kullanıcı engagement piramidi, saat × gün ısı haritası, şehir × etkinlik dağılımı ve "
        "kohort analizi gibi metrikler yer alıyor. Tüm hesaplamalar erişilebilir API verisi üzerinden "
        "üretilmiştir; resmi feedback tablosu henüz dahil değildir."
    )
    story.append(Paragraph(intro, styles["TR_Body"]))

    # ====== İÇİNDEKİLER ======
    story.append(PageBreak())
    story.append(Paragraph("İçindekiler", styles["TR_H1"]))
    toc_items = [
        "1. Genel Bakış & Aylık Trend",
        "2. Şehir Kırılımı",
        "3. Mutluluk / Mutsuzluk Endeksi",
        "4. Saat × Gün Aktivite Isı Haritası",
        "5. Kullanıcı Engagement Piramidi",
        "6. Kullanıcı Tier Analizi (Kamp, Yıldız, Parıltı, Kalp)",
        "7. En Aktif 15 Kullanıcı + En Çok Mention Edilen 20",
        "8. Top 25 Kanal",
        "9. Kanal Sentiment Sıralaması",
        "10. Etkinlik Tipleri Otomatik Kategorizasyon",
        "11. Şehir × Etkinlik Tipi Isı Haritası",
        "12. En Popüler 15 Etkinlik (Mention)",
        "13. En Mutlu Olunan 15 Etkinlik",
        "14. Etkinlik Takvimi (Aylık)",
        "15. En Viral 10 Post",
        "16. Reply / Tartışma Dinamikleri",
        "17. Top 15 Şikayet Konusu",
        "18. En Sevilen 15 Konu",
        "19. Cohort Analizi (yeni kullanıcı kazanımı)",
        "20. En Mutlu / Mutsuz 10 Gün",
        "21. Sezonsallık & Yıllık Karşılaştırma",
        "22. Sonuç & Notlar",
    ]
    for item in toc_items:
        story.append(Paragraph(item, styles["TR_TocItem"]))

    # ====== 1. GENEL BAKIŞ ======
    story.append(PageBreak())
    story.append(section_title("1. Genel Bakış & Aylık Trend", styles))
    story.append(Paragraph(
        f"Topluluk {period} aralığında <b>{fmt_number(overview['posts'])} post</b> üretti. "
        f"{fmt_number(overview['users'])} kullanıcı {fmt_number(overview['channels'])} aktif kanal içinde, "
        f"toplam <b>{fmt_number(overview['reactions'] or 0)} tepki</b> aldı. "
        f"Replyleri saymazsak ortalama post başına {(overview['reactions'] or 0) / max(overview['posts'], 1):.1f} tepki düşüyor — bu, ortalama topluluk reaksiyonunun ne kadar canlı olduğunu gösteriyor.",
        styles["TR_Body"],
    ))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Image(str(f_monthly), width=18 * cm, height=6.5 * cm))
    story.append(Paragraph("Aylık post hacmi. Pik: <b>2026 Nisan</b> (22.458 post). Dip: 2025 Eylül (3.838).",
                           styles["TR_Caption"]))

    # Aylık tablo
    monthly_table_rows = [["Ay", "Post", "Günlük kullanıcı toplamı"]]
    for m in data["monthly"]:
        monthly_table_rows.append([m["month"], fmt_number(m["posts"]), fmt_number(m["users_sum"])])
    story.append(styled_table(monthly_table_rows, col_widths=[3.5 * cm, 4 * cm, 6 * cm],
                              align_right=[1, 2], font_size=9))

    # ====== 2. ŞEHİR KIRILIMI ======
    story.append(PageBreak())
    story.append(section_title("2. Şehir Kırılımı", styles))
    story.append(Paragraph(
        "Postlar, çekildikleri kanal adından çıkarılan şehir kovalarına atanır. "
        "Şehir bilgisi taşımayan genel kanal akışı 'Genel / şehir dışı' altında toplanır. "
        "İlginç gözlem: <b>İzmir</b> kullanıcı başına en yüksek post üretkenliğine sahip (post / kullanıcı = "
        f"{37985 / 582:.0f}), İstanbul ise en geniş kullanıcı tabanına sahip ama post / kullanıcı oranı 18.1 ile en düşük.",
        styles["TR_Body"],
    ))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Image(str(f_cities), width=18 * cm, height=7.5 * cm))
    city_sorted = sorted(data["cities"], key=lambda r: r["post_count"], reverse=True)
    total_p = sum(c["post_count"] for c in city_sorted)
    rows = [["Şehir", "Post", "% Pay", "Tekil Kul.", "Post/Kul."]]
    for c in city_sorted:
        share = 100 * c["post_count"] / total_p if total_p else 0
        ppu = c["post_count"] / c["unique_users"] if c["unique_users"] else 0
        rows.append([c["city_bucket"], fmt_number(c["post_count"]), fmt_pct(share),
                     fmt_number(c["unique_users"]), f"{ppu:.1f}"])
    story.append(Spacer(1, 0.2 * cm))
    story.append(styled_table(rows, col_widths=[4.5 * cm, 3 * cm, 2.3 * cm, 3 * cm, 3 * cm],
                              align_right=[1, 2, 3, 4]))

    # ====== 3. MUTLULUK / MUTSUZLUK ENDEKSİ ======
    story.append(PageBreak())
    story.append(section_title("3. Mutluluk / Mutsuzluk Endeksi", styles))
    story.append(Paragraph(
        f"EMSI'nin özel tepki seti pozitif (blue_heart, joy, iyikivarsin, seversin, hakli, gunaydin…) "
        f"ve negatif (rezalet, tadimkacti, agla, yak, oha, yokbeolm…) olarak etiketlendi. "
        f"Toplamda <b>{fmt_number(total_pos)} pozitif</b> ve <b>{fmt_number(total_neg)} negatif</b> tepki sayıldı. "
        f"Genel mutluluk skoru: <b><font color='{hex_for(COLOR_POS)}'>{fmt_pct(overall_happiness, 2)}</font></b>. "
        f"Diğer bir deyişle her 100 duygusal tepkinin yaklaşık {overall_happiness:.0f}'i olumlu — "
        f"bu, topluluk normlarının destekleyici olduğunun bir göstergesi.",
        styles["TR_Body"],
    ))
    story.append(Image(str(f_sentiment), width=18 * cm, height=10 * cm))
    story.append(Paragraph(
        "Üstte mutlak hacim, altta normalize skor. Skor neredeyse hiç % 90'ın altına inmiyor — "
        "negatif tepkiler artsa bile pozitiflerin volümü çok daha yüksek.",
        styles["TR_Caption"],
    ))

    # ====== 4. SAAT × GÜN ISI HARITASI ======
    story.append(PageBreak())
    story.append(section_title("4. Saat × Gün Aktivite Isı Haritası", styles))
    story.append(Paragraph(
        "Postların ne zaman atıldığını gün-saat matrisinde gösterir. "
        "İlginç tespit: <b>hafta içi öğle ve ikindi saatleri</b> en yoğun zaman, hafta sonu (Cumartesi/Pazar) belirgin biçimde daha sessiz. "
        "Pratik yorum: EMSI bir 'iş günü chat ortamı' gibi davranıyor — insanlar etkinlikteyken değil, etkinlik beklerken yazıyor olabilir.",
        styles["TR_Body"],
    ))
    story.append(Image(str(f_heatmap), width=18 * cm, height=7 * cm))
    story.append(Paragraph("Daha koyu mavi = daha yoğun post. En koyu hücreler etiketlendi.", styles["TR_Caption"]))

    # ====== 5. KULLANICI ENGAGEMENT PİRAMİDİ ======
    story.append(PageBreak())
    story.append(section_title("5. Kullanıcı Engagement Piramidi", styles))
    silent = sum(1 for u in data["users"] if u["post_count"] == 1)
    super_users = sum(1 for u in data["users"] if u["post_count"] >= 500)
    story.append(Paragraph(
        f"Topluluk klasik bir 90-9-1 dağılımına benziyor ama daha agresif: <b>{silent} kullanıcı</b> "
        f"sadece <b>1 post</b> attı (toplam kullanıcının % {100*silent/max(len(data['users']),1):.1f}'i), "
        f"buna karşılık <b>{super_users} süper kullanıcı</b> 500+ post atarak hacmin omurgasını oluşturuyor.",
        styles["TR_Body"],
    ))
    story.append(Image(str(f_pyramid), width=18 * cm, height=6.5 * cm))
    story.append(Paragraph(
        "En aktif 81 kullanıcı (500+ post) tek başına topluluğun ses yüksekliğini taşıyor.",
        styles["TR_Caption"],
    ))

    # ====== 6. USERNAME TIER ANALİZİ ======
    story.append(PageBreak())
    story.append(section_title("6. Kullanıcı Tier Analizi — Kamp, Yıldız, Parıltı, Kalp", styles))
    story.append(Paragraph(
        "EMSI'de kullanıcı isimlerine eklenen emoji'ler bir tür rütbe/aidiyet sinyali gibi davranıyor. "
        "Kullanıcı isminin önündeki/sonundaki çadır, yıldız, parıltı, elmas ve mavi kalp işaretleri tier olarak "
        "etiketlendi. Aşağıdaki üç panel her grubun kullanıcı sayısını, ürettikleri post hacmini ve aldıkları "
        "tepkileri kıyaslıyor. <b>Çarpıcı sonuç:</b> Kamp etiketi taşıyan sadece <b>176 kişi</b>, "
        "<b>~50 bin post</b> üreterek kullanıcı başına ortalama 285 post atmış — düz isimli kullanıcılardan ~9x daha aktif.",
        styles["TR_Body"],
    ))
    story.append(Image(str(f_tiers), width=18 * cm, height=6.5 * cm))
    story.append(Paragraph(
        "Kamp ve Yıldız etiketli kullanıcılar topluluğun çekirdek üreticileri. "
        "Parıltı ve Kalp daha aksesuar nitelikli; sayıca az ama orta-yüksek aktiflikte.",
        styles["TR_Caption"],
    ))

    # ====== 7. TOP USERS + MENTIONS ======
    story.append(PageBreak())
    story.append(section_title("7. En Aktif 15 Kullanıcı + En Çok Mention Edilen 20", styles))
    story.append(Paragraph("Solda en çok post atan, sağda en çok @ alan kullanıcılar.", styles["TR_Body"]))
    top_users = data["users"][:15]
    user_rows = [["#", "Kullanıcı", "Post", "Kanal", "Tepki"]]
    for i, u in enumerate(top_users, 1):
        user_rows.append([str(i), strip_emoji(u["username"] or "")[:24] or "(isimsiz)",
                          fmt_number(u["post_count"]),
                          str(u["channels_used"] or 0), fmt_number(u["emoji_total"] or 0)])
    mention_rows = [["#", "Kullanıcı", "Mention"]]
    for i, m in enumerate(data["top_mentioned"][:20], 1):
        mention_rows.append([str(i), strip_emoji(m["username"])[:24] or "(isimsiz)", fmt_number(m["mentions"])])

    user_table = styled_table(user_rows, col_widths=[0.7 * cm, 3.5 * cm, 1.7 * cm, 1.4 * cm, 1.7 * cm],
                              align_right=[2, 3, 4], font_size=8.5)
    mention_table = styled_table(mention_rows, col_widths=[0.7 * cm, 4 * cm, 2.2 * cm],
                                  align_right=[2], header_color=COLOR_ACCENT_2, font_size=8.5)

    side_by_side = Table([[user_table, mention_table]], colWidths=[9.5 * cm, 7.5 * cm],
                          style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(Spacer(1, 0.2 * cm))
    story.append(side_by_side)
    story.append(Paragraph(
        "Mention listesinde dikkat çeken bir nokta: en aktif kullanıcı (endergelisenosasunakizi) aynı zamanda "
        "en çok mention edilen kullanıcı — sosyal grafın merkezindeki kişi.",
        styles["TR_Caption"],
    ))

    # ====== 8. TOP 25 KANAL ======
    story.append(PageBreak())
    story.append(section_title("8. Top 25 Kanal", styles))
    story.append(Paragraph(
        "Hacim olarak en büyük 25 kanal. <b>Emsi Tweet</b> tek başına 42 binden fazla post ile topluluğun "
        "ana akışı niteliğinde; ardından şehir kanalları (İzmir, Ankara, İstanbul, Kocaeli) ve Goygoy geliyor.",
        styles["TR_Body"],
    ))
    rows = [["#", "Kanal", "Post", "Kullanıcı", "Tepki"]]
    for i, c in enumerate(data["channels"][:25], 1):
        rows.append([str(i), strip_emoji(c["channel_name"] or "")[:32] or "(isimsiz)",
                     fmt_number(c["post_count"]),
                     fmt_number(c["unique_users"]), fmt_number(c["emoji_total"] or 0)])
    story.append(Spacer(1, 0.2 * cm))
    story.append(styled_table(rows, col_widths=[0.7 * cm, 7 * cm, 2.5 * cm, 2.5 * cm, 3 * cm],
                              align_right=[2, 3, 4], font_size=9))

    # ====== 9. KANAL SENTIMENT ======
    story.append(PageBreak())
    story.append(section_title("9. Kanal Sentiment Sıralaması", styles))
    story.append(Paragraph(
        "Her kanalın tepkilerinin pozitif oranı. Minimum 200 post filtresi uygulanmıştır. "
        "Tüm kanallar % 90+ pozitif — yine de aralarındaki sıralama, hangi kanalların 'iç açıcı', "
        "hangilerinin daha 'enerji düşürücü' yorum aldığını gösteriyor.",
        styles["TR_Body"],
    ))
    story.append(Image(str(f_channel_sent), width=18 * cm, height=8.5 * cm))

    # ====== 10. ETKİNLİK TİPLERİ ======
    story.append(PageBreak())
    story.append(section_title("10. Etkinlik Tipleri Otomatik Kategorizasyon", styles))
    story.append(Paragraph(
        "EMSI'de kayıtlı <b>170 etkinliğin</b> her biri ismine göre otomatik bir kategoriye atandı "
        "(parti & gece, spor, film, sohbet, workshop, vs.). Kurallar 16 farklı taksonomiyi kapsıyor; "
        "eşleşmeyen az sayıda etkinlik 'Diğer' olarak işaretlendi.",
        styles["TR_Body"],
    ))
    story.append(Image(str(f_event_types), width=18 * cm, height=8.5 * cm))
    story.append(Paragraph(
        "Spor & açık hava ile parti & gece etkinlikleri yarış halinde başı çekiyor; "
        "yardım & gönüllü etkinlikleri sayıca az ama topluluk kimliği açısından önemli.",
        styles["TR_Caption"],
    ))

    # ====== 11. ŞEHİR × ETKİNLİK TİPİ ======
    story.append(PageBreak())
    story.append(section_title("11. Şehir × Etkinlik Tipi Isı Haritası", styles))
    story.append(Paragraph(
        "Her şehrin hangi tip etkinliklere yöneldiğini gösteren ısı haritası. "
        "İstanbul her kategoride domine ederken, Ankara şiir & edebiyatta dikkat çekici bir ağırlığa sahip; "
        "İzmir parti & gece etkinliklerinde İstanbul'a göre orantılı olarak daha güçlü.",
        styles["TR_Body"],
    ))
    story.append(Image(str(f_city_event), width=18 * cm, height=10 * cm))

    # ====== 12. EN POPÜLER ETKİNLİKLER (mention) ======
    story.append(PageBreak())
    story.append(section_title("12. En Popüler 15 Etkinlik (Mention Sayısı)", styles))
    story.append(Paragraph(
        "Post içeriklerinde en çok @event-mention alan etkinlikler. Mention sayısı, etkinliğin "
        "topluluk içinde ne kadar konuşulduğunun bir göstergesi — katılım sayısından farklı, viralite/yankı ölçüsüdür.",
        styles["TR_Body"],
    ))
    rows = [["#", "Etkinlik", "Mention", "Tepki Toplamı"]]
    for i, e in enumerate(data["event_mentions"][:15], 1):
        name = strip_emoji(e["event_name"] or "")[:60] or "(isimsiz)"
        rows.append([str(i), name, fmt_number(e["mention_count"]), fmt_number(e["reactions_sum"] or 0)])
    story.append(Spacer(1, 0.2 * cm))
    story.append(styled_table(rows, col_widths=[0.7 * cm, 11 * cm, 2.5 * cm, 3 * cm],
                              align_right=[2, 3], font_size=9))

    # ====== 13. EN MUTLU OLUNAN ETKİNLİKLER ======
    story.append(PageBreak())
    story.append(section_title("13. En Mutlu Olunan 15 Etkinlik (Pozitif Tepki Toplamı)", styles))
    story.append(Paragraph(
        "Bu etkinlikler mention edildiklerinde en yüksek pozitif tepki hacmini topladılar. "
        "Aşağıdaki sıralama, sadece toplam post sayısına değil, etkinlikten bahsedilen postların ne kadar "
        "olumlu karşılandığına bakar.",
        styles["TR_Body"],
    ))
    story.append(Image(str(f_event_sat), width=18 * cm, height=9 * cm))

    # ====== 14. ETKİNLİK TAKVİMİ ======
    story.append(PageBreak())
    story.append(section_title("14. Etkinlik Takvimi (Aylık)", styles))
    story.append(Paragraph(
        "Her ay EMSI'nin kaç etkinlik üretmiş olduğunu gösterir. "
        "Bu seri, gerçek katılım değil, sisteme kaydedilen etkinlik sayısıdır.",
        styles["TR_Body"],
    ))
    story.append(Image(str(f_event_cal), width=18 * cm, height=6 * cm))

    # ====== 15. EN VİRAL POSTLAR ======
    story.append(PageBreak())
    story.append(section_title("15. En Viral 10 Post", styles))
    story.append(Paragraph(
        "Aldıkları toplam tepki sayısına göre topluluğu en çok hareketlendiren 10 post. "
        "Tüm bunlar büyük çoğunlukla <b>Emsi Tweet</b> kanalından çıkıyor.",
        styles["TR_Body"],
    ))
    rows = [["#", "Tarih", "Kanal", "Kullanıcı", "Tepki", "İçerik (kısaltılmış)"]]
    for i, p in enumerate(data["viral"][:10], 1):
        content = strip_emoji((p["content"] or "").replace("\n", " ").replace("@@", "@"))[:80]
        rows.append([
            str(i),
            (p["create_date"] or "")[:10],
            strip_emoji(p["channel_name"] or "")[:18] or "(isimsiz)",
            strip_emoji(p["username"] or "")[:18] or "(isimsiz)",
            fmt_number(p["emoji_total"] or 0),
            content,
        ])
    story.append(Spacer(1, 0.2 * cm))
    story.append(styled_table(rows,
                              col_widths=[0.6 * cm, 1.9 * cm, 2.8 * cm, 2.5 * cm, 1.5 * cm, 8 * cm],
                              align_right=[4], font_size=8))

    # ====== 16. REPLY DİNAMİKLERİ ======
    story.append(PageBreak())
    story.append(section_title("16. Reply / Tartışma Dinamikleri", styles))
    reply_rate = 100 * data["reply_stats"]["replies"] / max(overview["posts"], 1)
    story.append(Paragraph(
        f"Tüm postların <b>%{reply_rate:.1f}</b>'i reply niteliğinde "
        f"({fmt_number(data['reply_stats']['replies'])} reply / {fmt_number(data['reply_stats']['roots'])} kök post). "
        "Aşağıda en çok reply alan 10 post yer alıyor — bunlar topluluğun en çok tartıştığı veya yardımlaştığı içerikler.",
        styles["TR_Body"],
    ))
    rows = [["#", "Reply", "Kanal", "Kullanıcı", "İçerik"]]
    for i, p in enumerate(data["most_replied"][:10], 1):
        content = strip_emoji((p["content"] or "").replace("\n", " ").replace("@@", "@"))[:90]
        rows.append([str(i), str(p["replies"]),
                     strip_emoji(p["channel_name"] or "")[:18] or "(isimsiz)",
                     strip_emoji(p["username"] or "")[:18] or "(isimsiz)",
                     content])
    story.append(Spacer(1, 0.2 * cm))
    story.append(styled_table(rows,
                              col_widths=[0.6 * cm, 1.3 * cm, 3 * cm, 3 * cm, 9.5 * cm],
                              align_right=[1], font_size=8))

    # ====== 17. ŞİKAYET KONULARI ======
    story.append(PageBreak())
    story.append(section_title("17. Top 15 Şikayet Konusu", styles))
    story.append(Paragraph(
        "Post metinleri 15 şikayet kategorisi için anahtar kelime kümeleri ile tarandı. "
        "En kalabalık kategori beklenildiği gibi 'uygulama hatası / crash' — "
        "burası ürün ekibinin radarına en çok takılması gereken alan.",
        styles["TR_Body"],
    ))
    complaint_sorted = sorted(complaint, key=lambda x: -x[1])[:15]
    rows = [["#", "Konu", "Şikayet içeren post", "Toplam tepki"]]
    for i, (topic, cnt, react) in enumerate(complaint_sorted, 1):
        rows.append([str(i), topic, fmt_number(cnt), fmt_number(react)])
    story.append(Spacer(1, 0.2 * cm))
    story.append(styled_table(rows, col_widths=[0.7 * cm, 9 * cm, 3.5 * cm, 3 * cm],
                              align_right=[2, 3], header_color=COLOR_NEG))

    # ====== 18. EN SEVİLEN KONULAR ======
    story.append(PageBreak())
    story.append(section_title("18. En Sevilen 15 Konu", styles))
    story.append(Paragraph(
        "Aynı yaklaşımla, ancak bu kez topluluğun 'iyi vibe' konularını ölçtük. "
        "Post içeriklerinde belirli kelime kümeleri arandı ve hem post hem aldıkları tepki sayısı çıkarıldı. "
        "Toplulukta en çok konuşulan iyi konu: <b>Topluluk & Aidiyet</b>.",
        styles["TR_Body"],
    ))
    pos_sorted = sorted(positive, key=lambda x: -x[1])[:15]
    rows = [["#", "Konu", "Post", "Toplam tepki"]]
    for i, (topic, cnt, react) in enumerate(pos_sorted, 1):
        rows.append([str(i), topic, fmt_number(cnt), fmt_number(react)])
    story.append(Spacer(1, 0.2 * cm))
    story.append(styled_table(rows, col_widths=[0.7 * cm, 9 * cm, 3.5 * cm, 3 * cm],
                              align_right=[2, 3], header_color=COLOR_POS))

    story.append(Spacer(1, 0.3 * cm))
    story.append(Image(str(f_topics), width=18 * cm, height=6.5 * cm))

    # ====== 19. COHORT ======
    story.append(PageBreak())
    story.append(section_title("19. Cohort Analizi — Aylık Yeni Kullanıcı Kazanımı", styles))
    story.append(Paragraph(
        "Her ay topluluğa katılan (ilk post atan) yeni kullanıcı sayısı. "
        "<b>2024-12, 2025-01, 2026-04</b> belirgin kohort pikleri — oryantasyon dönemleriyle örtüşüyor olabilir. "
        "2025-09 ve 2025-10 ayları neredeyse durağan: yeni kullanıcı kazanımı bu pencerede askıya alınmış gibi duruyor.",
        styles["TR_Body"],
    ))
    story.append(Image(str(f_cohort), width=18 * cm, height=6 * cm))

    # ====== 20. MUTLU/MUTSUZ GÜNLER ======
    story.append(PageBreak())
    story.append(section_title("20. En Mutlu / Mutsuz 10 Gün", styles))
    story.append(Paragraph(
        "Her gün için pozitif/negatif tepki oranı hesaplandı (≥200 toplam tepki olan günler dahil). "
        "En düşük skorlu günler genelde gündemi etkileyen olaylara denk geliyor; en yüksekler ise büyük etkinlik gün(ler)ine.",
        styles["TR_Body"],
    ))
    story.append(Image(str(f_happy_sad), width=18 * cm, height=6 * cm))
    rows = [(d["day"], d["pos"], d["neg"], 100 * d["pos"] / max(d["pos"] + d["neg"], 1)) for d in data["daily_sentiment"]]
    happiest = sorted(rows, key=lambda r: -r[3])[:10]
    saddest = sorted(rows, key=lambda r: r[3])[:10]
    h_table = [["Tarih", "Pozitif", "Negatif", "Skor"]]
    for d, p, n, s in happiest:
        h_table.append([d, fmt_number(p), fmt_number(n), fmt_pct(s, 2)])
    s_table = [["Tarih", "Pozitif", "Negatif", "Skor"]]
    for d, p, n, s in saddest:
        s_table.append([d, fmt_number(p), fmt_number(n), fmt_pct(s, 2)])

    side = Table([[
        styled_table(h_table, col_widths=[2 * cm, 1.7 * cm, 1.5 * cm, 1.7 * cm],
                      align_right=[1, 2, 3], header_color=COLOR_POS, font_size=8.5),
        styled_table(s_table, col_widths=[2 * cm, 1.7 * cm, 1.5 * cm, 1.7 * cm],
                      align_right=[1, 2, 3], header_color=COLOR_NEG, font_size=8.5),
    ]], colWidths=[9 * cm, 9 * cm],
        style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(Spacer(1, 0.2 * cm))
    story.append(side)

    # ====== 21. SEZONSALLIK ======
    story.append(PageBreak())
    story.append(section_title("21. Sezonsallık & Yıllık Karşılaştırma", styles))
    story.append(Paragraph(
        "Aynı ayların yıllar arası karşılaştırması. 2025 ve 2026 eğrileri Nisan'da belirgin biçimde uçuşa geçiyor "
        "— muhtemelen oryantasyon ya da büyük etkinlik takvimleriyle ilgili. "
        "Yaz ayları (Tem-Ağu) düzenli olarak yüksek; Eylül ise her iki yılda da düşüş gösteriyor.",
        styles["TR_Body"],
    ))
    story.append(Image(str(f_seasonal), width=18 * cm, height=6 * cm))

    # ====== 22. SONUÇ ======
    story.append(PageBreak())
    story.append(section_title("22. Sonuç & Notlar", styles))
    story.append(Paragraph(
        "<b>Topluluk genel sağlığı:</b> Çok yüksek (mutluluk skoru % "
        f"{overall_happiness:.2f}). Negatif tepkiler hacim olarak küçük; toksisite işaretleri sınırlı. ",
        styles["TR_Body"],
    ))
    story.append(Spacer(1, 0.2 * cm))
    bullets = [
        ("Hacim", f"166.709 post / 2.834 kullanıcı — Nisan 2026 zirve, 22.458 post."),
        ("Mutluluk skoru", f"Her ay % 90'ın üzerinde. Toplam pozitif tepki negatife oranla ~23x."),
        ("En aktif kullanıcı tabanı", "Kamp etiketli 176 kişi — kullanıcı başına 285 post."),
        ("Etkinlik yapısı", "170 etkinlik, ağırlık parti & gece + spor & açık hava. İstanbul tüm tiplerde domine ediyor."),
        ("En çok mention edilen etkinlik", '"Şimdi Sana Ne DM\'ler Geliyordur" + spor pikniği etkinlikleri.'),
        ("Şikayet odakları", "Uygulama hatası / crash hâlâ açık ara en kalabalık şikayet kümesi."),
        ("Kanal yapısı", "Emsi Tweet tek başına 42 binden fazla post; gerçek 'feed' burası."),
        ("Sezonsallık", "Nisan ve yaz ayları zirveler; Eylül her yıl tekrarlanan dip."),
    ]
    for k, v in bullets:
        story.append(Paragraph(f"<b>{k}:</b> {v}", styles["TR_Body"]))

    story.append(Spacer(1, 0.6 * cm))
    story.append(section_rule())
    story.append(Spacer(1, 0.2 * cm))
    story.append(Paragraph("<b>Notlar & sınırlar</b>", styles["TR_Body"]))
    notes = [
        "Resmi feedback tabloları (admin/get-all-feedbacks) erişilebilir değil; şikayet metrikleri post metni taramasına dayanıyor.",
        "Şehir kovaları kanal adından çıkarılıyor; ileride event/şehir metadatası ile çapraz doğrulama yapılabilir.",
        "Sentiment skoru emoji setine bağlı — anahtar kelime tabanlı sentiment eklenirse hassasiyet artar.",
        "Etkinlik tipi sınıflandırması isim pattern eşleştirmesi yapar; manuel etiket ile düzeltilebilir.",
        "Reply'lerin kendi reply'leri çok derin olmadığı için ayrı thread derinlik analizi yapılmadı.",
    ]
    for n in notes:
        story.append(Paragraph(f"• {n}", styles["TR_Body_Sm"]))

    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    return OUTPUT_PDF


if __name__ == "__main__":
    out = build_pdf()
    print(f"OK -> {out}")
