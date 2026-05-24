"""
EMSI Veri Vault Demo Raporu

Demo amacıyla 4 bölüm içeren küçük ölçekli bir PDF raporu üretir:
1. Genel Bakış (Cover)
2. Şehir Kırılımı
3. Mutluluk / Mutsuzluk Endeksi
4. En Çok Şikayet Edilen Konular

Tam rapor onaylandıktan sonra `build_full_report.py` ile genişletilecek.
"""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib import font_manager

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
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
OUTPUT_PDF = REPORTS_DIR / "emsi_demo_rapor.pdf"
FIGURES_DIR = REPORTS_DIR / "figures_demo"

# Tasarım dili
COLOR_INK = colors.HexColor("#0F172A")        # Lacivert / metin
COLOR_MUTED = colors.HexColor("#475569")      # Gri açıklama
COLOR_ACCENT = colors.HexColor("#2563EB")     # Mavi başlık
COLOR_POS = colors.HexColor("#16A34A")        # Pozitif yeşil
COLOR_NEG = colors.HexColor("#DC2626")        # Negatif kırmızı
COLOR_BG = colors.HexColor("#F1F5F9")         # Hafif arkaplan
COLOR_RULE = colors.HexColor("#CBD5E1")       # Çizgi

# Türkçe karakter desteği için Arial Unicode kullan
FONT_TR_PATH = "/Library/Fonts/Arial Unicode.ttf"
FONT_TR = "ArialTR"

# Emoji sentiment sözlüğü
POSITIVE_EMOJIS = {
    "blue_heart", "joy", "gunaydin", "hosgeldin", "hakli", "kopke",
    "pirilpiril", "Emsi ", "Emsi", "muq", "artibir", "gelsarilalim",
    "queen", "iyikivarsin", "doru", "bolsans", "king", "seniyerim",
    "seversin", "muthis", "bende", "smile", "heart", "white_heart",
    "four_leaf_clover", "cherry_blossom", "iloveyou", "ahbe",
    "rolling_on_the_floor_laughing", "agabe", "goodgirl", "tmm",
    "mclogo", "wow", "grin", "pray", "kiralamk", "kiraliceamk",
    "pateteselcin", "sweat_smile", "olabilir", "asko ", "asko",
    "man_dancing", "lol", "got", "flag-tr",
}
NEGATIVE_EMOJIS = {
    "rezalet", "tadimkacti", "agla", "yak", "dustum", "oha",
    "yokbeolm", "yokyav", "ne",
}

# Şikayet anahtar kelimeleri (kategorilere ayrılmış)
COMPLAINT_TOPICS = {
    "Uygulama / Teknik Hata": ["sorun", "hata", "çalışmıyor", "calismiyor", "açılmıyor", "acilmiyor", "donuyor", "bug", "crash"],
    "Bildirim Sorunları": ["bildirim gelmiyor", "bildirim alm", "notification"],
    "Giriş / Login": ["giriş yap", "giris yap", "login", "şifre", "sifre", "sms gelmiyor"],
    "Etkinlik İade / İptal": ["iade", "iptal", "para iade", "geri ödeme"],
    "Bilet Sorunları": ["bilet", "bilet alamıyor", "qr kod"],
    "Mesajlaşma / DM": ["dm gelmiyor", "mesaj gitmiyor", "mesaj iletilmiyor"],
    "Feed / Akış": ["akış", "akis", "feed", "post görünmüyor", "post gorunmuyor"],
    "Profil Sorunları": ["profil", "fotoğraf yükle", "fotograf yukle", "avatar"],
    "Hesap / Üyelik": ["hesap silme", "hesap kapat", "kayıt", "kayit"],
    "Yavaşlık / Performans": ["yavaş", "yavas", "donuyor", "kasıyor", "kasiyor"],
}


# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------

def setup_fonts() -> None:
    pdfmetrics.registerFont(TTFont(FONT_TR, FONT_TR_PATH))
    # Matplotlib için de Türkçe destekli font
    font_manager.fontManager.addfont(FONT_TR_PATH)
    plt.rcParams["font.family"] = "Arial Unicode MS"
    plt.rcParams["axes.unicode_minus"] = False


def open_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def fmt_number(n: int | float) -> str:
    return f"{int(n):,}".replace(",", ".")


# ---------------------------------------------------------------------------
# Veri çekme
# ---------------------------------------------------------------------------

def fetch_overview(conn: sqlite3.Connection) -> dict:
    cur = conn.cursor()
    row = cur.execute("""
        SELECT
            COUNT(*) AS posts,
            COUNT(DISTINCT user_id) AS users,
            COUNT(DISTINCT source_channel_id) AS channels,
            SUM(emoji_total) AS reactions,
            MIN(create_date) AS first_date,
            MAX(create_date) AS last_date
        FROM raw_posts
    """).fetchone()
    return dict(row)


def fetch_cities(conn: sqlite3.Connection) -> list[dict]:
    cur = conn.cursor()
    rows = cur.execute("SELECT * FROM v_city_posts").fetchall()
    return [dict(r) for r in rows]


def fetch_monthly_activity(conn: sqlite3.Connection) -> list[dict]:
    cur = conn.cursor()
    rows = cur.execute("""
        SELECT
            substr(post_day, 1, 7) AS month,
            SUM(post_count) AS posts,
            SUM(unique_users) AS users_sum
        FROM v_daily_posts
        GROUP BY month
        ORDER BY month
    """).fetchall()
    return [dict(r) for r in rows]


def fetch_sentiment_monthly(conn: sqlite3.Connection) -> list[dict]:
    cur = conn.cursor()
    pos_keys = ",".join(f"'{e}'" for e in POSITIVE_EMOJIS)
    neg_keys = ",".join(f"'{e}'" for e in NEGATIVE_EMOJIS)
    rows = cur.execute(f"""
        SELECT
            substr(p.create_date, 1, 7) AS month,
            SUM(CASE WHEN pe.emoji_key IN ({pos_keys}) THEN pe.count ELSE 0 END) AS pos_reactions,
            SUM(CASE WHEN pe.emoji_key IN ({neg_keys}) THEN pe.count ELSE 0 END) AS neg_reactions
        FROM raw_posts p
        JOIN post_emojis pe ON pe.post_id = p.post_id
        GROUP BY month
        ORDER BY month
    """).fetchall()
    return [dict(r) for r in rows]


def fetch_top_complaint_topics(conn: sqlite3.Connection) -> list[tuple[str, int]]:
    cur = conn.cursor()
    results: list[tuple[str, int]] = []
    for topic, keywords in COMPLAINT_TOPICS.items():
        like_clauses = " OR ".join(["lower(content) LIKE ?" for _ in keywords])
        params = [f"%{k.lower()}%" for k in keywords]
        row = cur.execute(
            f"SELECT COUNT(*) AS c FROM v_posts_flat WHERE {like_clauses}",
            params,
        ).fetchone()
        results.append((topic, row["c"]))
    results.sort(key=lambda x: x[1], reverse=True)
    return results


# ---------------------------------------------------------------------------
# Grafik üretimi (matplotlib)
# ---------------------------------------------------------------------------

def style_axes(ax) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#94A3B8")
    ax.spines["bottom"].set_color("#94A3B8")
    ax.tick_params(colors="#475569", labelsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.3)


def chart_city_bars(cities: list[dict]) -> Path:
    cities_sorted = sorted(cities, key=lambda r: r["post_count"], reverse=True)
    labels = [c["city_bucket"] for c in cities_sorted]
    posts = [c["post_count"] for c in cities_sorted]
    users = [c["unique_users"] for c in cities_sorted]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.2))
    bars1 = ax1.bar(labels, posts, color="#2563EB", width=0.65)
    ax1.set_title("Şehir Bazında Post Sayısı", fontsize=12, fontweight="bold", color="#0F172A")
    ax1.set_ylabel("Post sayısı", fontsize=10)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}".replace(",", ".")))
    style_axes(ax1)
    for tick in ax1.get_xticklabels():
        tick.set_rotation(25)
        tick.set_ha("right")
    for bar, value in zip(bars1, posts):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), fmt_number(value),
                 ha="center", va="bottom", fontsize=8, color="#0F172A")

    bars2 = ax2.bar(labels, users, color="#16A34A", width=0.65)
    ax2.set_title("Şehir Bazında Aktif Kullanıcı", fontsize=12, fontweight="bold", color="#0F172A")
    ax2.set_ylabel("Tekil kullanıcı", fontsize=10)
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}".replace(",", ".")))
    style_axes(ax2)
    for tick in ax2.get_xticklabels():
        tick.set_rotation(25)
        tick.set_ha("right")
    for bar, value in zip(bars2, users):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), fmt_number(value),
                 ha="center", va="bottom", fontsize=8, color="#0F172A")

    plt.tight_layout()
    out = FIGURES_DIR / "city_bars.png"
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def chart_sentiment(monthly: list[dict]) -> Path:
    months = [r["month"] for r in monthly]
    pos = [r["pos_reactions"] or 0 for r in monthly]
    neg = [r["neg_reactions"] or 0 for r in monthly]
    ratios = []
    for p, n in zip(pos, neg):
        total = p + n
        ratios.append(100 * p / total if total else 0)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 5.5), gridspec_kw={"height_ratios": [3, 2]})

    width = 0.4
    x = range(len(months))
    ax1.bar([i - width / 2 for i in x], pos, width=width, color="#16A34A", label="Pozitif tepki")
    ax1.bar([i + width / 2 for i in x], neg, width=width, color="#DC2626", label="Negatif tepki")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(months, rotation=45, ha="right", fontsize=8)
    ax1.set_title("Aylık Pozitif vs Negatif Tepki Hacmi", fontsize=12, fontweight="bold", color="#0F172A")
    ax1.legend(frameon=False, fontsize=9)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}".replace(",", ".")))
    style_axes(ax1)

    ax2.plot(months, ratios, marker="o", color="#2563EB", linewidth=2)
    ax2.fill_between(range(len(months)), ratios, alpha=0.12, color="#2563EB")
    ax2.set_xticks(list(x))
    ax2.set_xticklabels(months, rotation=45, ha="right", fontsize=8)
    ax2.set_title("Mutluluk Skoru (%) – Pozitif / (Pozitif + Negatif)", fontsize=12, fontweight="bold", color="#0F172A")
    ax2.set_ylim(80, 102)
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}%"))
    style_axes(ax2)

    plt.tight_layout()
    out = FIGURES_DIR / "sentiment.png"
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def chart_complaints(topics: list[tuple[str, int]]) -> Path:
    top = topics[:10]
    labels = [t[0] for t in reversed(top)]
    values = [t[1] for t in reversed(top)]

    fig, ax = plt.subplots(figsize=(10, 4.6))
    bars = ax.barh(labels, values, color="#DC2626")
    ax.set_title("En Çok Şikayet Edilen 10 Konu (post içeren post sayısı)", fontsize=12, fontweight="bold", color="#0F172A")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}".replace(",", ".")))
    style_axes(ax)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="x", which="both", bottom=False, labelbottom=False)
    for bar, value in zip(bars, values):
        ax.text(bar.get_width() + max(values) * 0.01, bar.get_y() + bar.get_height() / 2,
                fmt_number(value), va="center", fontsize=9, color="#0F172A")

    plt.tight_layout()
    out = FIGURES_DIR / "complaints.png"
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# PDF üretimi
# ---------------------------------------------------------------------------

def build_styles():
    styles = getSampleStyleSheet()
    base = {"fontName": FONT_TR}
    styles.add(ParagraphStyle(
        name="TR_Title", parent=styles["Title"],
        fontName=FONT_TR, fontSize=26, leading=30,
        textColor=COLOR_INK, spaceAfter=2,
    ))
    styles.add(ParagraphStyle(
        name="TR_Subtitle", parent=styles["Normal"],
        fontName=FONT_TR, fontSize=12, leading=16,
        textColor=COLOR_MUTED, spaceAfter=18,
    ))
    styles.add(ParagraphStyle(
        name="TR_H1", parent=styles["Heading1"],
        fontName=FONT_TR, fontSize=18, leading=22,
        textColor=COLOR_ACCENT, spaceBefore=18, spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        name="TR_H2", parent=styles["Heading2"],
        fontName=FONT_TR, fontSize=13, leading=17,
        textColor=COLOR_INK, spaceBefore=10, spaceAfter=6,
    ))
    styles.add(ParagraphStyle(
        name="TR_Body", parent=styles["Normal"],
        fontName=FONT_TR, fontSize=10.5, leading=15,
        textColor=COLOR_INK,
    ))
    styles.add(ParagraphStyle(
        name="TR_Muted", parent=styles["Normal"],
        fontName=FONT_TR, fontSize=9, leading=13,
        textColor=COLOR_MUTED,
    ))
    styles.add(ParagraphStyle(
        name="TR_Caption", parent=styles["Normal"],
        fontName=FONT_TR, fontSize=8.5, leading=11,
        textColor=COLOR_MUTED, spaceBefore=4, spaceAfter=10,
        alignment=1,  # center
    ))
    return styles


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont(FONT_TR, 8)
    canvas.setFillColor(COLOR_MUTED)
    # Header çizgisi
    canvas.setStrokeColor(COLOR_RULE)
    canvas.setLineWidth(0.5)
    canvas.line(doc.leftMargin, A4[1] - 1.4 * cm, A4[0] - doc.rightMargin, A4[1] - 1.4 * cm)
    canvas.drawString(doc.leftMargin, A4[1] - 1.1 * cm, "EMSI Data Vault • Demo Raporu")
    canvas.drawRightString(A4[0] - doc.rightMargin, A4[1] - 1.1 * cm, datetime.now().strftime("%d.%m.%Y"))
    # Footer
    canvas.line(doc.leftMargin, 1.5 * cm, A4[0] - doc.rightMargin, 1.5 * cm)
    canvas.drawString(doc.leftMargin, 1.1 * cm, "Sayfa " + str(doc.page))
    canvas.drawRightString(A4[0] - doc.rightMargin, 1.1 * cm, "Veri kaynağı: emsi_posts_vault.sqlite")
    canvas.restoreState()


def metric_card(label: str, value: str, styles, color=COLOR_ACCENT, width=4.2 * cm):
    hex_color = "#" + color.hexval()[2:]
    label_p = Paragraph(f'<font color="#475569" size="9">{label}</font>', styles["TR_Body"])
    value_p = Paragraph(f'<font color="{hex_color}" size="18"><b>{value}</b></font>', styles["TR_Body"])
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
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), COLOR_RULE),
    ]))
    return tbl


def build_pdf():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    setup_fonts()
    conn = open_db()
    overview = fetch_overview(conn)
    cities = fetch_cities(conn)
    monthly = fetch_monthly_activity(conn)
    sentiment_monthly = fetch_sentiment_monthly(conn)
    topics = fetch_top_complaint_topics(conn)
    conn.close()

    city_chart = chart_city_bars(cities)
    sentiment_chart = chart_sentiment(sentiment_monthly)
    complaint_chart = chart_complaints(topics)

    styles = build_styles()
    doc = SimpleDocTemplate(
        str(OUTPUT_PDF),
        pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2.2 * cm, bottomMargin=2 * cm,
        title="EMSI Demo Raporu",
        author="EMSI Data Vault",
    )

    story = []

    # ====== KAPAK ======
    story.append(Spacer(1, 2 * cm))
    story.append(Paragraph("EMSI Topluluk Sağlığı Raporu", styles["TR_Title"]))
    story.append(Paragraph("Demo Sürüm • 4 Bölümlü Örnek Çıktı", styles["TR_Subtitle"]))
    story.append(section_rule())
    story.append(Spacer(1, 0.6 * cm))

    period = f"{overview['first_date'][:10]} → {overview['last_date'][:10]}"
    story.append(Paragraph(f"<b>Veri dönemi:</b> {period}", styles["TR_Body"]))
    story.append(Spacer(1, 0.4 * cm))

    # KPI kartları (eşit genişlikte ve geniş, böylece büyük sayılar tek satıra sığar)
    card_w = 4.25 * cm
    cards = [
        metric_card("Toplam post", fmt_number(overview["posts"]), styles, COLOR_ACCENT, card_w),
        metric_card("Tekil kullanıcı", fmt_number(overview["users"]), styles, COLOR_POS, card_w),
        metric_card("Aktif kanal", fmt_number(overview["channels"]), styles, COLOR_INK, card_w),
        metric_card("Toplam tepki", fmt_number(overview["reactions"] or 0), styles, COLOR_NEG, card_w),
    ]
    kpi_table = Table([cards], colWidths=[card_w] * 4)
    kpi_table.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(kpi_table)

    story.append(Spacer(1, 0.8 * cm))
    intro = (
        "Bu demo, EMSI Data Vault üzerinden çıkartılan örnek 4 bölümü içerir. Tam rapor "
        "onayı sonrası şehir × kanal kırılımları, kullanıcı segmentleri, etkinlik bazlı "
        "memnuniyet, haftalık trend, en yüksek etkileşim alan postlar, top 50 şikayet "
        "konusu, en çok sevilen 50 konu, oto-anomali tespiti ve daha fazlası eklenecektir."
    )
    story.append(Paragraph(intro, styles["TR_Body"]))

    # ====== BÖLÜM 1: GENEL BAKIŞ ======
    story.append(PageBreak())
    story.append(Paragraph("1. Genel Bakış", styles["TR_H1"]))
    story.append(Paragraph(
        f"Toplam {fmt_number(overview['posts'])} post, {fmt_number(overview['users'])} "
        f"tekil kullanıcı tarafından, {fmt_number(overview['channels'])} farklı kanalda üretildi. "
        f"Bu postlar üzerinde {fmt_number(overview['reactions'] or 0)} toplam tepki ölçüldü.",
        styles["TR_Body"],
    ))
    story.append(Spacer(1, 0.4 * cm))

    # Aylık aktivite mini tablo
    story.append(Paragraph("Aylık aktivite (özet)", styles["TR_H2"]))
    monthly_rows = [["Ay", "Post", "Kullanıcı (toplam günlük)"]]
    for m in monthly[-6:]:
        monthly_rows.append([m["month"], fmt_number(m["posts"]), fmt_number(m["users_sum"])])
    monthly_table = Table(monthly_rows, colWidths=[4 * cm, 4 * cm, 6 * cm])
    monthly_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), COLOR_ACCENT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), FONT_TR),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_BG]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, COLOR_RULE),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(monthly_table)
    story.append(Paragraph("Son 6 aydaki aktivite özeti. Tam raporda 18 aylık seri yer alacaktır.",
                           styles["TR_Caption"]))

    # ====== BÖLÜM 2: ŞEHİR KIRILIMI ======
    story.append(PageBreak())
    story.append(Paragraph("2. Şehir Kırılımı", styles["TR_H1"]))
    story.append(Paragraph(
        "Postların alındığı kanal isimlerinden çıkartılan kaba şehir kovaları. Şu an İstanbul, "
        "İzmir, Ankara, Kocaeli ve Diğer Şehirler ayrı bucket olarak; şehir bilgisi olmayan kanal "
        "akışı ise 'Genel / şehir dışı' altında toplanıyor.",
        styles["TR_Body"],
    ))
    story.append(Spacer(1, 0.3 * cm))

    story.append(Image(str(city_chart), width=18 * cm, height=7.5 * cm))
    story.append(Paragraph("Şehir bazında post hacmi ve aktif kullanıcı sayısı.", styles["TR_Caption"]))

    # Şehir tablosu
    city_sorted = sorted(cities, key=lambda r: r["post_count"], reverse=True)
    total_posts = sum(c["post_count"] for c in city_sorted)
    city_rows = [["Şehir", "Post", "% Pay", "Tekil Kullanıcı", "Posts / kullanıcı"]]
    for c in city_sorted:
        share = 100 * c["post_count"] / total_posts if total_posts else 0
        ppu = c["post_count"] / c["unique_users"] if c["unique_users"] else 0
        city_rows.append([
            c["city_bucket"],
            fmt_number(c["post_count"]),
            f"%{share:.1f}",
            fmt_number(c["unique_users"]),
            f"{ppu:.1f}",
        ])
    city_table = Table(city_rows, colWidths=[5 * cm, 3 * cm, 2.2 * cm, 3.6 * cm, 4 * cm])
    city_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), COLOR_ACCENT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), FONT_TR),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_BG]),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, COLOR_RULE),
    ]))
    story.append(Spacer(1, 0.2 * cm))
    story.append(city_table)

    # ====== BÖLÜM 3: MUTLULUK / MUTSUZLUK ENDEKSİ ======
    story.append(PageBreak())
    story.append(Paragraph("3. Mutluluk / Mutsuzluk Endeksi", styles["TR_H1"]))
    story.append(Paragraph(
        "EMSI içindeki özel tepki (emoji) kümeleri pozitif ve negatif olarak etiketlendi. "
        "Pozitif setinde <b>blue_heart, joy, hakli, iyikivarsin, seversin, gunaydin</b> gibi "
        "duygusal destek tepkileri; negatif setinde ise <b>rezalet, tadimkacti, agla, yak, "
        "oha, yokbeolm</b> gibi olumsuzluk tepkileri yer alıyor. Aşağıdaki grafikte aylık "
        "pozitif/negatif tepki hacimleri ve bunlardan türetilen mutluluk skoru (%) gösterilmiştir.",
        styles["TR_Body"],
    ))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Image(str(sentiment_chart), width=18 * cm, height=10 * cm))
    story.append(Paragraph(
        "Mutluluk skoru = pozitif_tepki / (pozitif_tepki + negatif_tepki). Skor "
        "% 100'e ne kadar yakınsa topluluk o kadar olumlu reaksiyon veriyor.",
        styles["TR_Caption"],
    ))

    # Özet skorlar
    total_pos = sum(r["pos_reactions"] or 0 for r in sentiment_monthly)
    total_neg = sum(r["neg_reactions"] or 0 for r in sentiment_monthly)
    overall = 100 * total_pos / (total_pos + total_neg) if (total_pos + total_neg) else 0
    summary_rows = [
        ["Toplam pozitif tepki", fmt_number(total_pos)],
        ["Toplam negatif tepki", fmt_number(total_neg)],
        ["Genel mutluluk skoru", f"%{overall:.2f}"],
    ]
    sum_table = Table(summary_rows, colWidths=[8 * cm, 4 * cm])
    sum_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), FONT_TR),
        ("FONTSIZE", (0, 0), (-1, -1), 10.5),
        ("TEXTCOLOR", (0, 0), (-1, -1), COLOR_INK),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, COLOR_RULE),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(sum_table)

    # ====== BÖLÜM 4: EN ÇOK ŞİKAYET EDİLEN KONULAR ======
    story.append(PageBreak())
    story.append(Paragraph("4. En Çok Şikayet Edilen 10 Konu", styles["TR_H1"]))
    story.append(Paragraph(
        "Post metinleri içinde geçen anahtar kelime kümeleri 10 konu başlığında toplandı. "
        "Bir post, ilgili konunun anahtar kelimelerinden en az birini içeriyorsa o konuya "
        "ait sayılır. Konuların kapsamı tam raporda daha ince taksonomi (50+ konu) ile "
        "genişletilecektir.",
        styles["TR_Body"],
    ))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Image(str(complaint_chart), width=18 * cm, height=8 * cm))

    # Şikayet tablo
    rows = [["#", "Konu", "Şikayet içeren post"]]
    for i, (topic, cnt) in enumerate(topics[:10], 1):
        rows.append([str(i), topic, fmt_number(cnt)])
    tbl = Table(rows, colWidths=[1.2 * cm, 11 * cm, 5.5 * cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), COLOR_NEG),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), FONT_TR),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_BG]),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("ALIGN", (2, 0), (2, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, COLOR_RULE),
    ]))
    story.append(Spacer(1, 0.2 * cm))
    story.append(tbl)

    story.append(Spacer(1, 0.5 * cm))
    story.append(section_rule())
    story.append(Spacer(1, 0.2 * cm))
    story.append(Paragraph(
        "<b>Tam rapor için aday bölümler</b>", styles["TR_Body"]
    ))
    story.append(Spacer(1, 0.15 * cm))
    next_items = [
        "Kanal × Şehir matris ısı haritası (top 25 kanal)",
        "Etkinlik bazlı memnuniyet skoru (mention edilen etkinlikler)",
        "En çok sevilen 50 konu (pozitif tepki / post oranı)",
        "En aktif 50 kullanıcı, en geniş erişimli 50 post",
        "Haftalık ve günlük trend serileri, yıllık karşılaştırma",
        "Anomali tespiti (ani şikayet artışı olan günler)",
        "Reply zincirleri ve tartışma yoğunluğu metrikleri",
        "Emoji × konu çapraz tablosu",
    ]
    # 2 sütunlu liste, son sayfa boş kalmasın
    pairs = [(next_items[i], next_items[i + 1] if i + 1 < len(next_items) else "")
             for i in range(0, len(next_items), 2)]
    rows = []
    for left, right in pairs:
        rows.append([
            Paragraph(f"• {left}", styles["TR_Body"]),
            Paragraph(f"• {right}" if right else "", styles["TR_Body"]),
        ])
    next_table = Table(rows, colWidths=[9 * cm, 9 * cm])
    next_table.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(next_table)

    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    return OUTPUT_PDF


if __name__ == "__main__":
    out = build_pdf()
    print(f"OK -> {out}")
