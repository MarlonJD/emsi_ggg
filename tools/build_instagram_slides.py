"""
EMSI Topluluk Raporu — Instagram Carousel Slaytları

1080x1350 (Instagram portrait, 4:5) formatında, paylaşılabilir tasarlı PNG seti üretir.

Çıktı: reports/instagram/slide_NN.png
"""

from __future__ import annotations

import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap

# Aynı veriyi build_full_report.py'deki sınıflandırma ile çekelim
import sys
sys.path.insert(0, str(Path(__file__).parent))
from build_full_report import (
    classify_event,
    POSITIVE_EMOJIS,
    NEGATIVE_EMOJIS,
    strip_emoji,
    _tr_lower,
)

ROOT = Path("/Users/marlonjd/Developer/mobile/emsi_swift")
DB_PATH = ROOT / "emsi_data_vault" / "emsi_posts_vault.sqlite"
OUT_DIR = ROOT / "reports" / "instagram"
FONT_PATH = "/Library/Fonts/Arial Unicode.ttf"

# Tasarım dili - dark mode Instagram için
BG = "#0B1220"           # deep navy
BG_CARD = "#111B2E"      # card
INK = "#F8FAFC"          # white text
INK_DIM = "#94A3B8"      # muted text
ACCENT = "#3B82F6"       # blue
ACCENT_2 = "#A78BFA"     # purple
POS = "#22C55E"          # green
NEG = "#EF4444"          # red
WARN = "#F59E0B"         # amber
PINK = "#EC4899"         # pink

W_IN, H_IN, DPI = 10.8, 13.5, 100  # 1080x1350

# Font setup
font_manager.fontManager.addfont(FONT_PATH)
plt.rcParams["font.family"] = "Arial Unicode MS"
plt.rcParams["axes.unicode_minus"] = False


def fmt_n(n) -> str:
    if n is None:
        return "0"
    return f"{int(n):,}".replace(",", ".")


def new_slide(bg=BG):
    fig = plt.figure(figsize=(W_IN, H_IN), dpi=DPI, facecolor=bg)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.set_facecolor(bg)
    ax.axis("off")
    return fig, ax


def add_brand_strip(ax, slide_n, total, color=ACCENT):
    # Üstte ince renkli bant ve marka
    ax.add_patch(mpatches.Rectangle((0, 98), 100, 2, color=color, ec="none"))
    ax.text(5, 95, "EMSI · TOPLULUK RAPORU 2026", fontsize=11,
            color=INK_DIM, fontweight="bold")
    ax.text(95, 95, f"{slide_n:02d} / {total}", fontsize=11,
            color=INK_DIM, fontweight="bold", ha="right")
    # Alt footer
    ax.add_patch(mpatches.Rectangle((0, 0), 100, 1.5, color=color, alpha=0.6, ec="none"))
    ax.text(5, 2.5, "Kaynak: emsi_posts_vault.sqlite · 166.709 post",
            fontsize=9, color=INK_DIM)
    ax.text(95, 2.5, "kaydır →", fontsize=10, color=INK_DIM,
            ha="right", fontweight="bold")


def save_slide(fig, name):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{name}.png"
    fig.savefig(out, dpi=DPI, facecolor=fig.get_facecolor())
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# Veri çekme
# ---------------------------------------------------------------------------

def fetch_data():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    pos_keys = ",".join(f"'{e}'" for e in POSITIVE_EMOJIS)
    neg_keys = ",".join(f"'{e}'" for e in NEGATIVE_EMOJIS)
    d = {}
    d["overview"] = dict(cur.execute("""
        SELECT COUNT(*) AS posts, COUNT(DISTINCT user_id) AS users,
               COUNT(DISTINCT source_channel_id) AS channels,
               SUM(emoji_total) AS reactions,
               MIN(create_date) AS first_date, MAX(create_date) AS last_date
        FROM raw_posts
    """).fetchone())
    d["cities"] = [dict(r) for r in cur.execute("SELECT * FROM v_city_posts").fetchall()]
    d["events"] = [dict(r) for r in cur.execute("SELECT name, city_name FROM sat_event_details").fetchall()]
    d["events_total"] = cur.execute("SELECT COUNT(*) FROM hub_event").fetchone()[0]
    d["hour_day"] = [dict(r) for r in cur.execute("""
        SELECT CAST(strftime('%w', create_date) AS INT) AS dow,
               CAST(strftime('%H', create_date) AS INT) AS hour, COUNT(*) AS n
        FROM raw_posts WHERE create_date IS NOT NULL
        GROUP BY dow, hour
    """).fetchall()]
    sent = cur.execute(f"""
        SELECT SUM(CASE WHEN pe.emoji_key IN ({pos_keys}) THEN pe.count ELSE 0 END) AS pos,
               SUM(CASE WHEN pe.emoji_key IN ({neg_keys}) THEN pe.count ELSE 0 END) AS neg
        FROM raw_posts p JOIN post_emojis pe ON pe.post_id = p.post_id
    """).fetchone()
    d["sentiment"] = dict(sent)

    d["users"] = [dict(r) for r in cur.execute("""
        SELECT username, post_count, channels_used, emoji_total
        FROM v_user_post_counts ORDER BY post_count DESC LIMIT 500
    """).fetchall()]

    d["users_all"] = [dict(r) for r in cur.execute("""
        SELECT username, post_count, emoji_total FROM v_user_post_counts
    """).fetchall()]

    d["viral"] = [dict(r) for r in cur.execute("""
        SELECT channel_name, username, emoji_total, substr(content,1,200) AS content, create_date
        FROM v_posts_flat ORDER BY emoji_total DESC LIMIT 5
    """).fetchall()]

    d["top_channels"] = [dict(r) for r in cur.execute("""
        SELECT * FROM v_channel_post_counts LIMIT 8
    """).fetchall()]

    d["event_mentions"] = [dict(r) for r in cur.execute("""
        SELECT pem.name AS event_name, COUNT(*) AS mention_count
        FROM post_event_mentions pem
        WHERE pem.name IS NOT NULL
        GROUP BY pem.event_id, pem.name
        ORDER BY mention_count DESC LIMIT 10
    """).fetchall()]

    # Topic counts
    from build_full_report import POSITIVE_TOPICS, fetch_topic_counts
    d["topics"] = fetch_topic_counts(conn, POSITIVE_TOPICS)
    d["topics"].sort(key=lambda x: -x[1])

    conn.close()
    return d


# ---------------------------------------------------------------------------
# Slayt 01: KAPAK
# ---------------------------------------------------------------------------

def slide_01_cover(d, slide_n, total):
    fig, ax = new_slide(BG)
    add_brand_strip(ax, slide_n, total)
    # Büyük başlık
    ax.text(50, 75, "EMSI", fontsize=110, color=INK,
            fontweight="bold", ha="center", va="center")
    ax.text(50, 64, "TOPLULUK RAPORU", fontsize=22, color=ACCENT,
            fontweight="bold", ha="center")
    # Süsleyici çizgi
    ax.plot([20, 80], [58, 58], color=ACCENT, linewidth=2)
    ax.text(50, 53, "2024 Aralık → 2026 Mayıs", fontsize=14,
            color=INK_DIM, ha="center")

    # 4 KPI grid
    kpis = [
        (fmt_n(d["overview"]["posts"]), "post", ACCENT),
        (fmt_n(d["overview"]["users"]), "kullanıcı", POS),
        (fmt_n(d["overview"]["channels"]), "kanal", ACCENT_2),
        (fmt_n(d["overview"]["reactions"]), "tepki", PINK),
    ]
    for i, (val, lab, c) in enumerate(kpis):
        col = i % 2
        row = i // 2
        x = 25 + col * 50
        y = 35 - row * 16
        ax.text(x, y + 4, val, fontsize=30, color=c, fontweight="bold", ha="center")
        ax.text(x, y - 3, lab, fontsize=13, color=INK_DIM, ha="center")

    return save_slide(fig, f"slide_{slide_n:02d}_cover")


# ---------------------------------------------------------------------------
# Slayt 02: MUTLULUK SKORU
# ---------------------------------------------------------------------------

def slide_02_happiness(d, slide_n, total):
    pos = d["sentiment"]["pos"]
    neg = d["sentiment"]["neg"]
    score = 100 * pos / max(pos + neg, 1)

    fig, ax = new_slide(BG)
    add_brand_strip(ax, slide_n, total, color=POS)
    ax.text(50, 88, "MUTLULUK SKORU", fontsize=16, color=POS,
            fontweight="bold", ha="center")

    # Devasa skor
    ax.text(50, 60, f"%{score:.2f}", fontsize=120, color=POS,
            fontweight="bold", ha="center", va="center")

    ax.text(50, 40, "Her 100 duygusal tepkinin", fontsize=18, color=INK, ha="center")
    ax.text(50, 35, f"yaklaşık {int(round(score))}'i olumlu.", fontsize=18, color=INK, ha="center")

    # Alt detay - pozitif / negatif sayılar
    ax.add_patch(mpatches.FancyBboxPatch((10, 12), 38, 14, boxstyle="round,pad=0.5",
                                          facecolor=BG_CARD, edgecolor=POS, linewidth=2))
    ax.text(29, 22, fmt_n(pos), fontsize=22, color=POS, fontweight="bold", ha="center")
    ax.text(29, 16, "pozitif tepki", fontsize=11, color=INK_DIM, ha="center")

    ax.add_patch(mpatches.FancyBboxPatch((52, 12), 38, 14, boxstyle="round,pad=0.5",
                                          facecolor=BG_CARD, edgecolor=NEG, linewidth=2))
    ax.text(71, 22, fmt_n(neg), fontsize=22, color=NEG, fontweight="bold", ha="center")
    ax.text(71, 16, "negatif tepki", fontsize=11, color=INK_DIM, ha="center")

    return save_slide(fig, f"slide_{slide_n:02d}_happiness")


# ---------------------------------------------------------------------------
# Slayt 03: ŞEHİR KIRILIMI
# ---------------------------------------------------------------------------

def slide_03_cities(d, slide_n, total):
    fig, ax = new_slide(BG)
    add_brand_strip(ax, slide_n, total, color=ACCENT)
    ax.text(50, 92, "ŞEHİRLER", fontsize=16, color=ACCENT,
            fontweight="bold", ha="center")
    ax.text(50, 87, "Topluluk nerede yazıyor?", fontsize=22, color=INK,
            fontweight="bold", ha="center")

    # Sub-axes for chart
    chart_ax = fig.add_axes([0.22, 0.18, 0.68, 0.55])
    chart_ax.set_facecolor(BG)
    cities = sorted(d["cities"], key=lambda r: r["post_count"], reverse=True)
    labels = [c["city_bucket"] for c in cities][::-1]
    posts = [c["post_count"] for c in cities][::-1]
    palette = [INK_DIM if "şehir dışı" in l.lower() else ACCENT for l in labels]
    bars = chart_ax.barh(labels, posts, color=palette, height=0.65)
    for s in chart_ax.spines.values():
        s.set_visible(False)
    chart_ax.tick_params(colors=INK, labelsize=13)
    chart_ax.set_xticks([])
    for b, v in zip(bars, posts):
        chart_ax.text(b.get_width() + max(posts) * 0.01,
                      b.get_y() + b.get_height() / 2,
                      fmt_n(v), va="center", fontsize=12,
                      color=INK, fontweight="bold")

    # İnsight kutu
    izmir = next(c for c in cities if "İzmir" in c["city_bucket"])
    istanbul = next(c for c in cities if "İstanbul" in c["city_bucket"])
    ax.add_patch(mpatches.FancyBboxPatch((6, 5.5), 88, 8, boxstyle="round,pad=0.4",
                                          facecolor=BG_CARD, edgecolor=ACCENT_2, linewidth=2))
    ipi_iz = izmir["post_count"] / izmir["unique_users"]
    ipi_is = istanbul["post_count"] / istanbul["unique_users"]
    ax.text(50, 10, f"İzmir'de kullanıcı başına {ipi_iz:.0f} post,  İstanbul'da {ipi_is:.0f}",
            fontsize=14, color=INK, ha="center", fontweight="bold")
    ax.text(50, 7.2, "→ En üretken şehir İzmir", fontsize=11, color=ACCENT_2, ha="center")

    return save_slide(fig, f"slide_{slide_n:02d}_cities")


# ---------------------------------------------------------------------------
# Slayt 04: HAFTA İÇİ vs HAFTA SONU
# ---------------------------------------------------------------------------

def slide_04_weekday(d, slide_n, total):
    grid = [[0] * 24 for _ in range(7)]
    for r in d["hour_day"]:
        grid[r["dow"]][r["hour"]] = r["n"]
    # Mon-Sun
    order = [1, 2, 3, 4, 5, 6, 0]
    weekday_total = sum(sum(grid[i]) for i in [1, 2, 3, 4, 5])
    weekend_total = sum(sum(grid[i]) for i in [0, 6])
    total_posts = weekday_total + weekend_total
    weekday_pct = 100 * weekday_total / total_posts
    weekend_pct = 100 - weekday_pct

    fig, ax = new_slide(BG)
    add_brand_strip(ax, slide_n, total, color=WARN)
    ax.text(50, 92, "İLGİNÇ TESPİT", fontsize=16, color=WARN,
            fontweight="bold", ha="center")
    ax.text(50, 84, "EMSI bir 'mesai chatı' gibi", fontsize=24, color=INK,
            fontweight="bold", ha="center")
    ax.text(50, 79, "Etkinlikteyken değil — etkinlik beklerken yazıyoruz", fontsize=12,
            color=INK_DIM, ha="center")

    # Donut chart
    chart_ax = fig.add_axes([0.20, 0.38, 0.60, 0.32])
    chart_ax.set_facecolor(BG)
    wedges, texts = chart_ax.pie([weekday_pct, weekend_pct],
                                   colors=[ACCENT, INK_DIM],
                                   startangle=90, counterclock=False,
                                   wedgeprops={"width": 0.35, "edgecolor": BG, "linewidth": 4})
    chart_ax.text(0, 0.05, f"%{weekday_pct:.0f}", fontsize=46,
                  color=INK, fontweight="bold", ha="center", va="center")
    chart_ax.text(0, -0.30, "hafta içi", fontsize=14, color=INK_DIM, ha="center", va="center")

    # Lejant
    ax.add_patch(mpatches.Rectangle((20, 28), 3, 2.5, color=ACCENT))
    ax.text(25, 29.2, f"Hafta içi (Pzt-Cum)  ·  %{weekday_pct:.1f}",
            fontsize=12, color=INK, va="center")
    ax.add_patch(mpatches.Rectangle((20, 23), 3, 2.5, color=INK_DIM))
    ax.text(25, 24.2, f"Hafta sonu (Cmt-Pzr)  ·  %{weekend_pct:.1f}",
            fontsize=12, color=INK, va="center")

    # Saat pikleri
    hourly_totals = [sum(grid[i][h] for i in range(7)) for h in range(24)]
    peak_hour = max(range(24), key=lambda h: hourly_totals[h])
    ax.add_patch(mpatches.FancyBboxPatch((10, 8), 80, 8,
                                          boxstyle="round,pad=0.4",
                                          facecolor=BG_CARD, edgecolor=WARN, linewidth=2))
    ax.text(50, 12.5, f"En aktif saat: {peak_hour:02d}:00 ile {peak_hour+1:02d}:00 arası ({fmt_n(hourly_totals[peak_hour])} post)",
            fontsize=12, color=INK, ha="center", fontweight="bold")

    return save_slide(fig, f"slide_{slide_n:02d}_weekday")


# ---------------------------------------------------------------------------
# Slayt 05: KAMP ETIKETI 9X
# ---------------------------------------------------------------------------

def slide_05_camp_tier(d, slide_n, total):
    # Compute tiers
    user_counts = Counter()
    post_counts = Counter()
    for u in d["users_all"]:
        n = u["username"] or ""
        if n.startswith("🏕") or "🏕" in n[:3]:
            t = "Kamp"
        elif n.startswith("Deleted"):
            t = "Silinmiş"
        else:
            t = "Düz isim"
        user_counts[t] += 1
        post_counts[t] += u["post_count"] or 0

    camp_avg = post_counts["Kamp"] / max(user_counts["Kamp"], 1)
    plain_avg = post_counts["Düz isim"] / max(user_counts["Düz isim"], 1)
    multiplier = camp_avg / max(plain_avg, 1)

    fig, ax = new_slide(BG)
    add_brand_strip(ax, slide_n, total, color=POS)
    ax.text(50, 92, "RÜTBE / TIER", fontsize=16, color=POS,
            fontweight="bold", ha="center")
    ax.text(50, 84, "Kamp etiketi taşıyanlar", fontsize=22, color=INK,
            fontweight="bold", ha="center")
    ax.text(50, 79, f"kullanıcı başına {multiplier:.1f}x daha üretken",
            fontsize=14, color=INK_DIM, ha="center")

    # İki kart yan yana
    cards = [
        ("KAMP", user_counts["Kamp"], post_counts["Kamp"], camp_avg, POS),
        ("Düz isim", user_counts["Düz isim"], post_counts["Düz isim"], plain_avg, INK_DIM),
    ]
    for i, (name, n_user, n_post, avg, color) in enumerate(cards):
        x = 7 + i * 47
        ax.add_patch(mpatches.FancyBboxPatch((x, 28), 40, 42,
                                              boxstyle="round,pad=0.5",
                                              facecolor=BG_CARD,
                                              edgecolor=color, linewidth=3))
        ax.text(x + 20, 65, name, fontsize=18, color=color,
                fontweight="bold", ha="center")
        ax.text(x + 20, 58, f"{n_user}", fontsize=14, color=INK_DIM, ha="center")
        ax.text(x + 20, 54, "kullanıcı", fontsize=10, color=INK_DIM, ha="center")
        ax.text(x + 20, 46, fmt_n(n_post), fontsize=22, color=INK,
                fontweight="bold", ha="center")
        ax.text(x + 20, 41, "toplam post", fontsize=10, color=INK_DIM, ha="center")
        ax.text(x + 20, 35, f"{avg:.0f}", fontsize=28, color=color,
                fontweight="bold", ha="center")
        ax.text(x + 20, 30, "post / kullanıcı", fontsize=10, color=INK_DIM, ha="center")

    # Highlight
    ax.add_patch(mpatches.FancyBboxPatch((10, 12), 80, 10,
                                          boxstyle="round,pad=0.4",
                                          facecolor=POS, edgecolor=POS, alpha=0.15))
    ax.text(50, 17.5, f"{multiplier:.1f}x daha aktif",
            fontsize=22, color=POS, fontweight="bold", ha="center")

    return save_slide(fig, f"slide_{slide_n:02d}_camp")


# ---------------------------------------------------------------------------
# Slayt 06: EN VIRAL POST
# ---------------------------------------------------------------------------

def slide_06_viral(d, slide_n, total):
    fig, ax = new_slide(BG)
    add_brand_strip(ax, slide_n, total, color=PINK)
    ax.text(50, 92, "EN VIRAL POST", fontsize=16, color=PINK,
            fontweight="bold", ha="center")

    top = d["viral"][0]
    reactions = top["emoji_total"]
    ax.text(50, 80, fmt_n(reactions), fontsize=80, color=PINK,
            fontweight="bold", ha="center", va="center")
    ax.text(50, 67, "tepki tek bir postta", fontsize=14,
            color=INK_DIM, ha="center")

    # Post kutu
    content = strip_emoji((top["content"] or "").replace("@@", "@"))
    if len(content) > 110:
        content = content[:110] + "…"
    user = strip_emoji(top["username"] or "(silindi)") or "(silindi)"
    ch = strip_emoji(top["channel_name"] or "")

    ax.add_patch(mpatches.FancyBboxPatch((7, 22), 86, 36,
                                          boxstyle="round,pad=0.5",
                                          facecolor=BG_CARD, edgecolor=PINK, linewidth=2))
    ax.text(11, 51, f"@{user}", fontsize=14, color=PINK,
            fontweight="bold", ha="left")
    ax.text(11, 47, f"#{ch}  ·  {top['create_date'][:10]}", fontsize=10,
            color=INK_DIM, ha="left")
    # İçerik
    # word wrap manuel
    words = content.split()
    lines = []
    cur = ""
    for w in words:
        if len(cur) + len(w) + 1 > 50:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    for i, line in enumerate(lines[:5]):
        ax.text(11, 41 - i * 3.2, line, fontsize=12, color=INK, ha="left")

    return save_slide(fig, f"slide_{slide_n:02d}_viral")


# ---------------------------------------------------------------------------
# Slayt 07: TOP KONULAR
# ---------------------------------------------------------------------------

def slide_07_topics(d, slide_n, total):
    fig, ax = new_slide(BG)
    add_brand_strip(ax, slide_n, total, color=ACCENT_2)
    ax.text(50, 92, "EN ÇOK KONUŞULAN", fontsize=16, color=ACCENT_2,
            fontweight="bold", ha="center")
    ax.text(50, 86, "Topluluğun favori 7 konusu", fontsize=20, color=INK,
            fontweight="bold", ha="center")

    top7 = d["topics"][:7]
    chart_ax = fig.add_axes([0.24, 0.10, 0.65, 0.67])
    chart_ax.set_facecolor(BG)
    labels = [t[0] for t in top7][::-1]
    values = [t[1] for t in top7][::-1]
    palette = [POS, ACCENT, ACCENT_2, PINK, WARN, "#06B6D4", "#F472B6"][::-1]
    bars = chart_ax.barh(labels, values, color=palette, height=0.65)
    for s in chart_ax.spines.values():
        s.set_visible(False)
    chart_ax.tick_params(colors=INK, labelsize=13)
    chart_ax.set_xticks([])
    for b, v in zip(bars, values):
        chart_ax.text(b.get_width() + max(values) * 0.01,
                      b.get_y() + b.get_height() / 2,
                      fmt_n(v) + " post",
                      va="center", fontsize=11, color=INK_DIM,
                      fontweight="bold")
    return save_slide(fig, f"slide_{slide_n:02d}_topics")


# ---------------------------------------------------------------------------
# Slayt 08: EN POPÜLER ETKİNLİK
# ---------------------------------------------------------------------------

def slide_08_top_event(d, slide_n, total):
    fig, ax = new_slide(BG)
    add_brand_strip(ax, slide_n, total, color=WARN)
    ax.text(50, 92, "EN POPÜLER ETKİNLİKLER", fontsize=16, color=WARN,
            fontweight="bold", ha="center")
    ax.text(50, 86, "Toplulukta en çok bahsedilen 7 etkinlik", fontsize=14,
            color=INK_DIM, ha="center")

    top7 = d["event_mentions"][:7]
    y = 75
    for i, e in enumerate(top7, 1):
        name = strip_emoji(e["event_name"] or "")
        if len(name) > 40:
            name = name[:40] + "…"
        ax.add_patch(mpatches.FancyBboxPatch((6, y - 6), 88, 8,
                                              boxstyle="round,pad=0.3",
                                              facecolor=BG_CARD,
                                              edgecolor=WARN if i == 1 else BG_CARD,
                                              linewidth=2 if i == 1 else 0))
        # numara
        ax.text(11, y - 2, f"{i}", fontsize=18,
                color=WARN if i == 1 else INK_DIM,
                fontweight="bold", ha="center")
        ax.text(20, y - 1.5, name, fontsize=13, color=INK, ha="left",
                fontweight="bold" if i == 1 else "normal", va="center")
        ax.text(89, y - 1.5, f"{e['mention_count']} mention", fontsize=11,
                color=WARN, ha="right", va="center", fontweight="bold")
        y -= 9

    return save_slide(fig, f"slide_{slide_n:02d}_events")


# ---------------------------------------------------------------------------
# Slayt 09: ETKİNLİK TİPLERİ
# ---------------------------------------------------------------------------

def slide_09_event_types(d, slide_n, total):
    counter = Counter()
    for e in d["events"]:
        counter[classify_event(e["name"])] += 1
    top8 = counter.most_common(8)

    fig, ax = new_slide(BG)
    add_brand_strip(ax, slide_n, total, color=ACCENT_2)
    ax.text(50, 92, "ETKİNLİK TİPLERİ", fontsize=16, color=ACCENT_2,
            fontweight="bold", ha="center")
    ax.text(50, 85, f"{d['events_total']} etkinlik · 16 kategori", fontsize=14,
            color=INK_DIM, ha="center")

    # Bar chart
    chart_ax = fig.add_axes([0.24, 0.10, 0.66, 0.65])
    chart_ax.set_facecolor(BG)
    labels = [t[0] for t in top8][::-1]
    values = [t[1] for t in top8][::-1]
    palette = [PINK, "#06B6D4", WARN, POS, ACCENT_2, ACCENT, "#F472B6", "#A855F7"][::-1]
    bars = chart_ax.barh(labels, values, color=palette, height=0.7)
    for s in chart_ax.spines.values():
        s.set_visible(False)
    chart_ax.tick_params(colors=INK, labelsize=12)
    chart_ax.set_xticks([])
    for b, v in zip(bars, values):
        chart_ax.text(b.get_width() + max(values) * 0.015,
                      b.get_y() + b.get_height() / 2,
                      str(v), va="center", fontsize=12, color=INK,
                      fontweight="bold")
    return save_slide(fig, f"slide_{slide_n:02d}_event_types")


# ---------------------------------------------------------------------------
# Slayt 10: ŞEHİR × ETKİNLİK ÖZETİ
# ---------------------------------------------------------------------------

def slide_10_city_events(d, slide_n, total):
    """Her şehrin top 3 etkinlik kategorisini grid olarak göster."""
    by_city = defaultdict(lambda: Counter())
    for e in d["events"]:
        if not e["city_name"]:
            continue
        t = classify_event(e["name"])
        by_city[e["city_name"]][t] += 1

    cities_sorted = sorted(by_city.items(), key=lambda kv: -sum(kv[1].values()))

    fig, ax = new_slide(BG)
    add_brand_strip(ax, slide_n, total, color=PINK)
    ax.text(50, 92, "ŞEHRİN İMZASI", fontsize=16, color=PINK,
            fontweight="bold", ha="center")
    ax.text(50, 85, "Her şehir etkinliklerini neye ayırıyor?", fontsize=14,
            color=INK_DIM, ha="center")

    palette = [ACCENT, POS, ACCENT_2, WARN]
    y = 75
    for i, (city, types) in enumerate(cities_sorted):
        color = palette[i % len(palette)]
        top3 = types.most_common(3)
        total_e = sum(types.values())
        ax.add_patch(mpatches.FancyBboxPatch((6, y - 14), 88, 15,
                                              boxstyle="round,pad=0.4",
                                              facecolor=BG_CARD, edgecolor=color, linewidth=2))
        # Şehir adı + total
        ax.text(11, y - 3, city, fontsize=18, color=color, fontweight="bold",
                ha="left", va="center")
        ax.text(11, y - 7.5, f"{total_e} etkinlik", fontsize=10,
                color=INK_DIM, ha="left", va="center")
        # Top 3 kategori
        for j, (cat, cnt) in enumerate(top3):
            xx = 40 + j * 19
            ax.text(xx, y - 3, str(cnt), fontsize=20, color=INK,
                    fontweight="bold", ha="center", va="center")
            ax.text(xx, y - 8, cat, fontsize=8, color=INK_DIM,
                    ha="center", va="center")
        y -= 17

    return save_slide(fig, f"slide_{slide_n:02d}_city_events")


# ---------------------------------------------------------------------------
# Slayt 11: TOP KANAL
# ---------------------------------------------------------------------------

def slide_11_channels(d, slide_n, total):
    fig, ax = new_slide(BG)
    add_brand_strip(ax, slide_n, total, color=ACCENT)
    ax.text(50, 92, "EN BÜYÜK KANALLAR", fontsize=16, color=ACCENT,
            fontweight="bold", ha="center")
    ax.text(50, 86, "Postların çıktığı 7 büyük akış", fontsize=14,
            color=INK_DIM, ha="center")

    top7 = d["top_channels"][:7]
    chart_ax = fig.add_axes([0.24, 0.10, 0.66, 0.65])
    chart_ax.set_facecolor(BG)
    labels = [strip_emoji(c["channel_name"] or "")[:24] or "(isimsiz)" for c in top7][::-1]
    values = [c["post_count"] for c in top7][::-1]
    palette = [ACCENT if l != "Emsi Tweet" else PINK for l in labels]
    bars = chart_ax.barh(labels, values, color=palette, height=0.7)
    for s in chart_ax.spines.values():
        s.set_visible(False)
    chart_ax.tick_params(colors=INK, labelsize=12)
    chart_ax.set_xticks([])
    for b, v in zip(bars, values):
        chart_ax.text(b.get_width() + max(values) * 0.01,
                      b.get_y() + b.get_height() / 2,
                      fmt_n(v), va="center", fontsize=11,
                      color=INK, fontweight="bold")
    return save_slide(fig, f"slide_{slide_n:02d}_channels")


# ---------------------------------------------------------------------------
# Slayt 12: KAPANIŞ
# ---------------------------------------------------------------------------

def slide_12_outro(d, slide_n, total):
    fig, ax = new_slide(BG)
    add_brand_strip(ax, slide_n, total, color=POS)

    ax.text(50, 75, "DAHA NELER VAR?", fontsize=14, color=POS,
            fontweight="bold", ha="center")
    ax.text(50, 67, "22 bölümlük tam rapor", fontsize=28, color=INK,
            fontweight="bold", ha="center")
    ax.text(50, 62, "166.709 postun ardındaki hikaye", fontsize=14,
            color=INK_DIM, ha="center")

    items = [
        ("Mutluluk Endeksi", "% 95.62 genel skor"),
        ("Saat × Gün Isı Haritası", "topluluk ne zaman aktif?"),
        ("Engagement Piramidi", "839 sessiz, 81 süper kullanıcı"),
        ("Kohort Analizi", "aylık yeni kullanıcı kazanımı"),
        ("Reply Dinamikleri", "% 22.6 tartışma oranı"),
        ("En Mutlu / Mutsuz Günler", "% 99.83 → % 81.13"),
    ]
    y = 50
    for label, sub in items:
        ax.add_patch(mpatches.Circle((11, y), 0.8, color=POS))
        ax.text(15, y + 0.5, label, fontsize=13, color=INK,
                fontweight="bold", ha="left", va="center")
        ax.text(15, y - 2.5, sub, fontsize=10, color=INK_DIM, ha="left", va="center")
        y -= 6.5

    # CTA
    ax.add_patch(mpatches.FancyBboxPatch((15, 4.5), 70, 8,
                                          boxstyle="round,pad=0.4",
                                          facecolor=POS, edgecolor=POS))
    ax.text(50, 8.7, "TAM RAPOR · emsi_full_rapor.pdf",
            fontsize=14, color=BG, fontweight="bold", ha="center", va="center")

    return save_slide(fig, f"slide_{slide_n:02d}_outro")


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

def main():
    data = fetch_data()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    slides = [
        slide_01_cover,
        slide_02_happiness,
        slide_03_cities,
        slide_04_weekday,
        slide_05_camp_tier,
        slide_06_viral,
        slide_07_topics,
        slide_08_top_event,
        slide_09_event_types,
        slide_10_city_events,
        slide_11_channels,
        slide_12_outro,
    ]
    total = len(slides)
    paths = []
    for i, fn in enumerate(slides, 1):
        p = fn(data, i, total)
        paths.append(p)
        print(f"  ✓ {p.name}")
    print(f"\nOK -> {OUT_DIR}  ({total} slayt)")


if __name__ == "__main__":
    main()
