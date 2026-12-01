import math
import os
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = r"E:\Dev\focuslock\docs\store"
ICON_PATH = os.path.join(OUT_DIR, "icon-512.png")
MUSIC_PATH = r"E:\Dev\focuslock\app\src\main\assets\music\leberch-ambient-piano-626367.mp3"
FFMPEG = r"C:\Users\HP\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe"

FONT_SERIF = r"C:\Windows\Fonts\georgia.ttf"
FONT_LIGHT = r"C:\Windows\Fonts\segoeuil.ttf"
FONT_REG = r"C:\Windows\Fonts\segoeui.ttf"
FONT_SEMI = r"C:\Windows\Fonts\segoeuisl.ttf"
FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"

# Calm-inspired FocusLock v1.0.9 Palette
BG_TOP = (9, 13, 26)
BG_MID = (17, 27, 52)
BG_BOT = (7, 10, 20)
ACCENT = (110, 184, 255)      # Calm Sky
ACCENT_2 = (165, 148, 255)    # Twilight Lavender
MINT = (110, 231, 183)        # Aurora Mint
FG = (244, 247, 255)
MUTED = (148, 163, 194)
GLASS_FILL = (22, 32, 58, 195)
GLASS_BORDER = (255, 255, 255, 38)
ACCENT_BORDER = (110, 184, 255, 120)


def font(path, size):
    return ImageFont.truetype(path, int(size))


def make_twilight_bg(w, h, accent=ACCENT, accent2=ACCENT_2):
    col = Image.new("RGBA", (1, h))
    px = col.load()
    for y in range(h):
        t = y / max(1, h - 1)
        if t < 0.5:
            u = t * 2.0
            c = tuple(int(BG_TOP[i] + (BG_MID[i] - BG_TOP[i]) * u) for i in range(3))
        else:
            u = (t - 0.5) * 2.0
            c = tuple(int(BG_MID[i] + (BG_BOT[i] - BG_MID[i]) * u) for i in range(3))
        px[0, y] = (*c, 255)
    img = col.resize((w, h), Image.BILINEAR)

    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow, "RGBA")
    r1 = int(min(w, h) * 0.55)
    gd.ellipse((int(w * 0.55 - r1), int(h * 0.12 - r1), int(w * 0.55 + r1), int(h * 0.12 + r1)),
               fill=(*accent, 42))
    r2 = int(min(w, h) * 0.52)
    gd.ellipse((int(w * 0.18 - r2), int(h * 0.82 - r2), int(w * 0.18 + r2), int(h * 0.82 + r2)),
               fill=(*accent2, 34))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=int(min(w, h) * 0.14)))
    return Image.alpha_composite(img, glow)


def draw_centered_text(draw, cx, y, text, fnt, fill):
    bbox = draw.textbbox((0, 0), text, font=fnt)
    tw = bbox[2] - bbox[0]
    draw.text((cx - tw / 2, y), text, font=fnt, fill=fill)
    return bbox[3] - bbox[1]


def draw_pill(draw, box, fill, border=None, border_w=2, radius=None):
    x0, y0, x1, y1 = box
    r = radius if radius is not None else (y1 - y0) // 2
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=border, width=border_w if border else 0)


def draw_glow_circle(base, cx, cy, r, color, max_alpha=75):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*color, max_alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(radius=int(r * 0.42)))
    return Image.alpha_composite(base, layer)


# Crisp vector icons (no missing Unicode glyphs!)
def draw_icon_check(d, x, y, s, color):
    d.line([(x, y + s * 0.55), (x + s * 0.36, y + s * 0.9), (x + s, y + s * 0.15)], fill=color, width=3)


def draw_icon_music(d, cx, cy, r, color):
    # Clean equalizer / soundwave bars
    bars = [(-10, 0.55), (-3, 0.95), (4, 0.7), (11, 0.45)]
    for dx, h_ratio in bars:
        bh = int(r * h_ratio)
        d.rounded_rectangle((cx + dx - 2, cy - bh, cx + dx + 2, cy + bh), radius=2, fill=color)


def draw_icon_star(d, cx, cy, r, color):
    pts = []
    for i in range(8):
        ang = i * math.pi / 4 - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.38
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts, fill=color)


def draw_icon_ring(d, cx, cy, r, color):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color, width=3)
    d.ellipse((cx - r * 0.32, cy - r * 0.32, cx + r * 0.32, cy + r * 0.32), fill=color)


def draw_icon_clock(d, cx, cy, r, color):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color, width=3)
    d.line([(cx, cy), (cx, cy - r * 0.55)], fill=color, width=3)
    d.line([(cx, cy), (cx + r * 0.45, cy + r * 0.18)], fill=color, width=3)


def draw_icon_pause(d, cx, cy, h, color):
    w = 5
    gap = 6
    d.rounded_rectangle((cx - gap - w, cy - h // 2, cx - gap, cy + h // 2), radius=2, fill=color)
    d.rounded_rectangle((cx + gap, cy - h // 2, cx + gap + w, cy + h // 2), radius=2, fill=color)


def draw_status_bar(draw, sw):
    f_time = font(FONT_BOLD, 24)
    draw.text((42, 20), "9:41", font=f_time, fill=FG)
    rx = sw - 46
    draw.rounded_rectangle((rx - 38, 26, rx, 44), radius=4, outline=(*FG, 200), width=2)
    draw.rounded_rectangle((rx - 34, 30, rx - 8, 40), radius=2, fill=FG)
    draw.rectangle((rx + 2, 31, rx + 5, 39), fill=(*FG, 200))
    for i, bh in enumerate([8, 12, 16, 20]):
        bx = rx - 78 + i * 7
        draw.rectangle((bx, 44 - bh, bx + 4, 44), fill=FG)


def draw_bottom_nav(draw, sw, sh, active_idx=0):
    nav_h = 84
    margin = 26
    y1 = sh - 28
    y0 = y1 - nav_h
    draw_pill(draw, (margin, y0, sw - margin, y1), fill=(18, 26, 48, 235), border=GLASS_BORDER, border_w=2, radius=42)
    items = ["Focus", "Stats", "Awards", "Style"]
    slot_w = (sw - 2 * margin - 16) / 4
    f_nav = font(FONT_BOLD, 21)
    for i, label in enumerate(items):
        sx0 = margin + 8 + i * slot_w
        sx1 = sx0 + slot_w
        cx = (sx0 + sx1) / 2
        if i == active_idx:
            draw_pill(draw, (int(sx0 + 4), y0 + 10, int(sx1 - 4), y1 - 10),
                      fill=(*ACCENT, 48), border=(*ACCENT, 130), border_w=2, radius=32)
            col = FG
        else:
            col = MUTED
        bbox = draw.textbbox((0, 0), label, font=f_nav)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((cx - tw / 2, (y0 + y1) / 2 - th / 2 - 2), label, font=f_nav, fill=col)


# ---------------- SCREEN RENDERERS (720 x 1520 phone screen) ----------------

def render_screen_focus(pulse=1.0, minutes=25):
    sw, sh = 720, 1520
    img = make_twilight_bg(sw, sh)
    cx = sw // 2
    img = draw_glow_circle(img, cx, 550, int(230 * pulse), ACCENT, max_alpha=72)
    d = ImageDraw.Draw(img, "RGBA")
    draw_status_bar(d, sw)

    # Top Greeting
    d.text((38, 92), "GOOD EVENING", font=font(FONT_BOLD, 20), fill=ACCENT)
    d.text((38, 120), "Find your focus.", font=font(FONT_SERIF, 46), fill=FG)

    # Aligned 2-column Streak + Breathing pills (exact v1.0.9 fix!)
    py0, py1 = 196, 262
    gap = 16
    half_w = (sw - 76 - gap) // 2
    draw_pill(d, (38, py0, 38 + half_w, py1), fill=GLASS_FILL, border=ACCENT_BORDER, border_w=2)
    draw_centered_text(d, 38 + half_w / 2, py0 + 18, "7 day streak  •  14h", font(FONT_SEMI, 22), FG)

    bx0 = 38 + half_w + gap
    draw_pill(d, (bx0, py0, bx0 + half_w, py1), fill=GLASS_FILL, border=ACCENT_BORDER, border_w=2)
    draw_centered_text(d, bx0 + half_w / 2, py0 + 18, "Breathing Exercise", font(FONT_BOLD, 22), ACCENT)

    # Breathing Halo Timer Dial
    dial_cy = 550
    dial_r = 205
    d.ellipse((cx - dial_r, dial_cy - dial_r, cx + dial_r, dial_cy + dial_r),
              outline=(255, 255, 255, 28), width=12)
    sweep = int((minutes / 120.0) * 360)
    d.arc((cx - dial_r, dial_cy - dial_r, cx + dial_r, dial_cy + dial_r),
          start=-90, end=-90 + sweep, fill=ACCENT, width=12)

    # - and + buttons
    for sign, bx in [("−", cx - 135), ("+", cx + 135)]:
        d.ellipse((bx - 34, dial_cy - 34, bx + 34, dial_cy + 34), fill=GLASS_FILL, outline=GLASS_BORDER, width=2)
        draw_centered_text(d, bx, dial_cy - 24, sign, font(FONT_LIGHT, 38), FG)

    draw_centered_text(d, cx, dial_cy - 68, str(minutes), font(FONT_LIGHT, 112), FG)
    draw_centered_text(d, cx, dial_cy + 58, "MINUTES", font(FONT_BOLD, 20), MUTED)

    # Preset chips
    presets = [15, 25, 45, 60, 90]
    chip_w = 114
    chip_gap = 16
    start_x = (sw - (len(presets) * chip_w + (len(presets) - 1) * chip_gap)) // 2
    cy0, cy1 = 800, 862
    for i, m in enumerate(presets):
        x0 = start_x + i * (chip_w + chip_gap)
        sel = (m == minutes)
        draw_pill(d, (x0, cy0, x0 + chip_w, cy1),
                  fill=(*ACCENT, 52) if sel else GLASS_FILL,
                  border=ACCENT if sel else GLASS_BORDER, border_w=2)
        draw_centered_text(d, x0 + chip_w / 2, cy0 + 16, f"{m}m",
                           font(FONT_BOLD if sel else FONT_REG, 24), ACCENT if sel else MUTED)

    # Ambient Soundscape Card
    draw_pill(d, (38, 904, sw - 38, 1024), fill=GLASS_FILL, border=ACCENT_BORDER, border_w=2, radius=32)
    d.ellipse((64, 932, 128, 996), fill=(*ACCENT, 45))
    draw_icon_music(d, 96, 964, 16, ACCENT)
    d.text((150, 930), "AMBIENT SOUNDSCAPE", font=font(FONT_BOLD, 17), fill=ACCENT)
    d.text((150, 958), "Ambient Piano • Playing", font=font(FONT_SEMI, 26), fill=FG)
    draw_pill(d, (sw - 178, 940, sw - 62, 990), fill=(*ACCENT, 45), border=(*ACCENT, 120), border_w=2)
    draw_centered_text(d, sw - 120, 952, "Active", font(FONT_BOLD, 21), ACCENT)

    # Lock Ready Indicator
    draw_pill(d, (38, 1054, sw - 38, 1134), fill=(18, 28, 52, 180), border=(*MINT, 95), border_w=2, radius=26)
    draw_icon_check(d, 66, 1082, 22, MINT)
    d.text((102, 1078), "DND & Screen Lock Protection Ready", font=font(FONT_SEMI, 23), fill=MINT)

    # Primary CTA Pill
    draw_pill(d, (38, 1170, sw - 38, 1272), fill=ACCENT, border=(255, 255, 255, 70), border_w=2, radius=51)
    draw_centered_text(d, cx, 1202, "Begin Focus Session", font(FONT_BOLD, 30), (8, 12, 24))

    draw_bottom_nav(d, sw, sh, active_idx=0)
    return img


def render_screen_lock(time_str="24:18", progress=0.72):
    sw, sh = 720, 1520
    img = make_twilight_bg(sw, sh, accent=ACCENT, accent2=ACCENT_2)
    cx = sw // 2
    img = draw_glow_circle(img, cx, 640, 260, ACCENT, max_alpha=80)
    d = ImageDraw.Draw(img, "RGBA")

    # Status pill
    draw_pill(d, (cx - 210, 165, cx + 210, 220), fill=(*ACCENT, 36), border=(*ACCENT, 120), border_w=2)
    draw_centered_text(d, cx, 179, "DEEP FOCUS IN PROGRESS", font(FONT_BOLD, 21), ACCENT)

    draw_centered_text(d, cx, 254, "Stay present.", font(FONT_SERIF, 48), FG)
    draw_centered_text(d, cx, 316, "Notifications silenced • Apps locked", font(FONT_REG, 24), MUTED)

    # Countdown Halo
    cy = 650
    r = 225
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255, 26), width=12)
    d.arc((cx - r, cy - r, cx + r, cy + r), start=-90, end=-90 + int(360 * progress), fill=ACCENT, width=12)
    draw_centered_text(d, cx, cy - 62, time_str, font(FONT_LIGHT, 104), FG)
    draw_centered_text(d, cx, cy + 62, "REMAINING", font(FONT_BOLD, 20), MUTED)

    # Ambient audio pill with crisp drawn pause icon
    draw_pill(d, (cx - 220, 965, cx + 220, 1052), fill=GLASS_FILL, border=ACCENT_BORDER, border_w=2)
    draw_icon_pause(d, cx - 152, 1008, 22, ACCENT)
    d.text((cx - 122, 991), "Pause Ambient Sound", font=font(FONT_SEMI, 26), fill=FG)

    # Bottom controls
    draw_pill(d, (cx - 140, 1290, cx + 140, 1362), fill=(255, 255, 255, 16), border=GLASS_BORDER, border_w=2)
    draw_centered_text(d, cx, 1312, "End Early", font(FONT_SEMI, 24), MUTED)
    draw_centered_text(d, cx, 1392, "Requires 5 math problems to unlock", font(FONT_REG, 20), (120, 136, 168))
    return img


def render_screen_breathing(orb_scale=0.88, phase="INHALE", prompt="Breathe in slowly", sec="3s", cycle_prog=0.45):
    sw, sh = 720, 1520
    img = make_twilight_bg(sw, sh, accent=MINT, accent2=ACCENT)
    cx = sw // 2
    cy = 720
    max_r = 225
    orb_r = int(max_r * orb_scale)

    img = draw_glow_circle(img, cx, cy, int(max_r * 1.15), MINT, max_alpha=int(88 * orb_scale))
    d = ImageDraw.Draw(img, "RGBA")
    draw_status_bar(d, sw)

    # Top row: Session complete badge + Skip button
    draw_pill(d, (38, 92, 460, 146), fill=(*MINT, 34), border=(*MINT, 115), border_w=2)
    draw_icon_check(d, 62, 108, 18, MINT)
    d.text((92, 106), "SESSION COMPLETE · 25M", font=font(FONT_BOLD, 20), fill=MINT)

    draw_pill(d, (sw - 178, 92, sw - 38, 146), fill=GLASS_FILL, border=GLASS_BORDER, border_w=2)
    draw_centered_text(d, sw - 108, 106, "Skip  ×", font(FONT_SEMI, 22), MUTED)

    draw_centered_text(d, cx, 182, "Take a deep breath.", font(FONT_SERIF, 50), FG)
    draw_centered_text(d, cx, 248, "Your phone is unlocked. Pause for 3 slow breaths.", font(FONT_REG, 22), MUTED)

    # 3 Technique Cards
    techs = [("Calm Breath", "4 · 2 · 6", True), ("Box Breath", "4 · 4 · 4 · 4", False), ("4-7-8 Relax", "4 · 7 · 8", False)]
    cw = (sw - 76 - 24) // 3
    for i, (t_name, t_ratio, sel) in enumerate(techs):
        tx0 = 38 + i * (cw + 12)
        draw_pill(d, (tx0, 314, tx0 + cw, 412),
                  fill=(*MINT, 44) if sel else GLASS_FILL,
                  border=MINT if sel else GLASS_BORDER, border_w=2, radius=26)
        draw_centered_text(d, tx0 + cw / 2, 332, t_name, font(FONT_BOLD, 21), FG if sel else MUTED)
        draw_centered_text(d, tx0 + cw / 2, 368, t_ratio, font(FONT_BOLD, 20), MINT if sel else MUTED)

    # Expanding Halo Orb
    petal_r = min(int(orb_r * 1.14), int(max_r * 1.05))
    d.ellipse((cx - petal_r, cy - petal_r, cx + petal_r, cy + petal_r), fill=(*MINT, 34))
    d.ellipse((cx - orb_r, cy - orb_r, cx + orb_r, cy + orb_r), fill=(*MINT, 62), outline=(*MINT, 150), width=3)
    d.ellipse((cx - max_r, cy - max_r, cx + max_r, cy + max_r), outline=(255, 255, 255, 28), width=8)
    d.arc((cx - max_r, cy - max_r, cx + max_r, cy + max_r),
          start=-90, end=-90 + int(360 * cycle_prog), fill=MINT, width=9)

    draw_centered_text(d, cx, cy - 72, phase, font(FONT_BOLD, 22), MINT)
    draw_centered_text(d, cx, cy - 32, prompt, font(FONT_SERIF, 36), FG)
    draw_centered_text(d, cx, cy + 28, sec, font(FONT_LIGHT, 64), FG)

    # Bottom info cards
    bw = (sw - 76 - 16) // 2
    draw_pill(d, (38, 1020, 38 + bw, 1132), fill=GLASS_FILL, border=GLASS_BORDER, border_w=2, radius=28)
    draw_centered_text(d, 38 + bw / 2, 1042, "BREATH CYCLES", font(FONT_BOLD, 17), MUTED)
    draw_centered_text(d, 38 + bw / 2, 1076, "2 of 3 breaths", font(FONT_BOLD, 26), FG)

    rx0 = 38 + bw + 16
    draw_pill(d, (rx0, 1020, rx0 + bw, 1132), fill=GLASS_FILL, border=(*MINT, 115), border_w=2, radius=28)
    draw_centered_text(d, rx0 + bw / 2, 1042, "AMBIENT SOUND", font(FONT_BOLD, 17), MUTED)
    draw_icon_music(d, rx0 + bw // 2 - 66, 1092, 11, MINT)
    d.text((rx0 + bw // 2 - 42, 1076), "Playing", font=font(FONT_BOLD, 26), fill=MINT)

    # Primary CTA
    draw_pill(d, (38, 1220, sw - 38, 1322), fill=MINT, border=(255, 255, 255, 70), border_w=2, radius=51)
    draw_centered_text(d, cx, 1252, "Finish Wind-Down", font(FONT_BOLD, 30), (8, 12, 24))
    return img


def render_screen_stats():
    sw, sh = 720, 1520
    img = make_twilight_bg(sw, sh)
    d = ImageDraw.Draw(img, "RGBA")
    draw_status_bar(d, sw)

    d.text((38, 92), "MINDFUL ANALYTICS", font=font(FONT_BOLD, 20), fill=ACCENT)
    d.text((38, 120), "Your Focus Journey", font=font(FONT_SERIF, 46), fill=FG)

    # Segmented toggle
    draw_pill(d, (38, 198, sw - 38, 272), fill=GLASS_FILL, border=GLASS_BORDER, border_w=2, radius=37)
    mid = sw // 2
    draw_pill(d, (46, 206, mid - 4, 264), fill=ACCENT, radius=29)
    draw_centered_text(d, (46 + mid - 4) / 2, 220, "Last 7 Days", font(FONT_BOLD, 24), (8, 12, 24))
    draw_centered_text(d, (mid + 4 + sw - 46) / 2, 220, "Last 30 Days", font(FONT_SEMI, 24), MUTED)

    # Hero Total Card + Integrated Share Action
    draw_pill(d, (38, 302, sw - 38, 594), fill=GLASS_FILL, border=ACCENT_BORDER, border_w=2, radius=36)
    d.text((68, 330), "14h 25m", font=font(FONT_LIGHT, 74), fill=FG)
    d.text((68, 416), "Focused in the last 7 days", font=font(FONT_REG, 23), fill=MUTED)
    draw_pill(d, (sw - 260, 354, sw - 66, 412), fill=(*ACCENT, 42), border=(*ACCENT, 115), border_w=2, radius=24)
    draw_centered_text(d, sw - 163, 370, "6/7 active days", font(FONT_BOLD, 21), ACCENT)

    d.line((68, 468, sw - 68, 468), fill=(255, 255, 255, 24), width=2)

    # Share Focus Story Card Row
    draw_pill(d, (64, 490, sw - 64, 570), fill=(255, 255, 255, 14), border=GLASS_BORDER, border_w=2, radius=24)
    d.ellipse((82, 506, 130, 554), fill=(*ACCENT, 48))
    draw_icon_star(d, 106, 530, 12, ACCENT)
    d.text((146, 504), "Share Focus Story Card", font=font(FONT_BOLD, 22), fill=FG)
    d.text((146, 534), "Export your 7-day progress image", font=font(FONT_REG, 18), fill=MUTED)
    draw_pill(d, (sw - 216, 508, sw - 82, 552), fill=(*ACCENT, 52), border=(*ACCENT, 125), border_w=2, radius=20)
    draw_centered_text(d, sw - 149, 518, "Share  >", font(FONT_BOLD, 20), ACCENT)

    # 3 Bento Metric Tiles with crisp vector icons
    tiles = [("ring", "18", "Sessions"), ("clock", "2h 03m", "Daily Avg"), ("star", "7d", "Streak")]
    tw = (sw - 76 - 28) // 3
    for i, (ico, val, lbl) in enumerate(tiles):
        tx0 = 38 + i * (tw + 14)
        draw_pill(d, (tx0, 622, tx0 + tw, 780), fill=GLASS_FILL, border=GLASS_BORDER, border_w=2, radius=30)
        if ico == "ring":
            draw_icon_ring(d, tx0 + 36, 654, 12, ACCENT)
        elif ico == "clock":
            draw_icon_clock(d, tx0 + 36, 654, 12, ACCENT)
        else:
            draw_icon_star(d, tx0 + 36, 654, 13, ACCENT)
        d.text((tx0 + 24, 682), val, font=font(FONT_BOLD, 36), fill=FG)
        d.text((tx0 + 24, 732), lbl, font=font(FONT_SEMI, 20), fill=MUTED)

    # Bar Chart Card
    draw_pill(d, (38, 808, sw - 38, 1170), fill=GLASS_FILL, border=GLASS_BORDER, border_w=2, radius=36)
    d.text((68, 838), "Daily Focus Rhythm", font=font(FONT_BOLD, 26), fill=FG)
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    vals = [0.65, 0.85, 0.45, 0.95, 0.78, 0.30, 0.88]
    chart_base_y = 1094
    max_h = 195
    bar_w = 56
    bar_gap = (sw - 136 - 7 * bar_w) // 6
    for i, (day, v) in enumerate(zip(days, vals)):
        bx0 = 68 + i * (bar_w + bar_gap)
        bh = int(max_h * v)
        draw_pill(d, (bx0, chart_base_y - bh, bx0 + bar_w, chart_base_y),
                  fill=ACCENT if i != 5 else (110, 184, 255, 135), radius=14)
        draw_centered_text(d, bx0 + bar_w / 2, chart_base_y + 16, day, font(FONT_SEMI, 20), MUTED)

    # Sunday Reflection Card
    draw_pill(d, (38, 1198, sw - 38, 1344), fill=GLASS_FILL, border=GLASS_BORDER, border_w=2, radius=30)
    d.text((68, 1226), "Sunday Evening Reflection", font=font(FONT_BOLD, 25), fill=FG)
    d.text((68, 1266), "Weekly summary every Sunday at 6 PM", font=font(FONT_REG, 21), fill=MUTED)
    draw_pill(d, (sw - 148, 1246, sw - 66, 1292), fill=ACCENT, radius=23)
    d.ellipse((sw - 108, 1250, sw - 70, 1288), fill=(8, 12, 24))

    draw_bottom_nav(d, sw, sh, active_idx=1)
    return img


def render_screen_awards():
    sw, sh = 720, 1520
    img = make_twilight_bg(sw, sh, accent=ACCENT_2, accent2=ACCENT)
    d = ImageDraw.Draw(img, "RGBA")
    draw_status_bar(d, sw)

    d.text((38, 92), "MILESTONES", font=font(FONT_BOLD, 20), fill=ACCENT_2)
    d.text((38, 120), "Your Achievements", font=font(FONT_SERIF, 46), fill=FG)

    # Hero Lifetime Focus Card
    draw_pill(d, (38, 198, sw - 38, 412), fill=GLASS_FILL, border=(*ACCENT_2, 125), border_w=2, radius=36)
    d.text((68, 224), "TOTAL LIFETIME FOCUS", font=font(FONT_BOLD, 18), fill=MUTED)
    d.text((68, 256), "42h 15m", font=font(FONT_LIGHT, 68), fill=FG)
    draw_pill(d, (sw - 252, 240, sw - 66, 296), fill=(*ACCENT_2, 48), border=(*ACCENT_2, 130), border_w=2, radius=24)
    draw_centered_text(d, sw - 159, 256, "4 / 8 Unlocked", font(FONT_BOLD, 21), ACCENT_2)

    # Progress bar
    d.text((68, 344), "Next Milestone: 50 Hours Deep Work (84%)", font=font(FONT_SEMI, 20), fill=MUTED)
    draw_pill(d, (68, 376, sw - 68, 392), fill=(255, 255, 255, 22), radius=8)
    draw_pill(d, (68, 376, int(68 + (sw - 136) * 0.84), 392), fill=ACCENT_2, radius=8)

    # Award Cards
    awards = [
        ("star", "First Focus", "Completed your first locked session", True, 1.0, ACCENT),
        ("ring", "7-Day Streak", "Focused 7 consecutive days in a row", True, 1.0, MINT),
        ("star", "25 Hours Club", "Logged 25+ hours of deep work", True, 1.0, ACCENT_2),
        ("clock", "50 Hours Scholar", "42h / 50h — Almost there!", False, 0.84, ACCENT),
        ("ring", "100 Hours Master", "42h / 100h — Lifetime mastery", False, 0.42, MUTED),
    ]
    y = 440
    for ico, title, desc, earned, prog, col in awards:
        h = 152 if earned else 166
        draw_pill(d, (38, y, sw - 38, y + h),
                  fill=GLASS_FILL,
                  border=(*col, 115) if earned else GLASS_BORDER, border_w=2, radius=30)
        mcx, mcy = 104, y + h // 2
        d.ellipse((mcx - 40, mcy - 40, mcx + 40, mcy + 40),
                  fill=(*col, 48) if earned else (255, 255, 255, 14),
                  outline=(*col, 160) if earned else GLASS_BORDER, width=2)
        ic_col = col if earned else MUTED
        if ico == "star":
            draw_icon_star(d, mcx, mcy, 18, ic_col)
        elif ico == "clock":
            draw_icon_clock(d, mcx, mcy, 16, ic_col)
        else:
            draw_icon_ring(d, mcx, mcy, 16, ic_col)

        d.text((166, y + 28), title, font=font(FONT_BOLD, 28), fill=FG if earned else MUTED)
        d.text((166, y + 66), desc, font=font(FONT_REG, 21), fill=MUTED)
        if earned:
            draw_pill(d, (sw - 202, y + 32, sw - 64, y + 74), fill=(*col, 44), border=(*col, 110), border_w=2, radius=20)
            draw_centered_text(d, sw - 133, y + 41, "Unlocked", font(FONT_BOLD, 19), col)
        else:
            draw_pill(d, (166, y + 114, sw - 68, y + 128), fill=(255, 255, 255, 22), radius=7)
            draw_pill(d, (166, y + 114, int(166 + (sw - 234) * prog), y + 128), fill=ACCENT, radius=7)
        y += h + 18

    draw_bottom_nav(d, sw, sh, active_idx=2)
    return img


def wrap_in_phone_mockup(screen_img, target_w=640):
    scale = target_w / screen_img.width
    sw = int(screen_img.width * scale)
    sh = int(screen_img.height * scale)
    scr = screen_img.resize((sw, sh), Image.LANCZOS)

    bezel = max(12, int(sw * 0.028))
    pad = 48
    fw = sw + bezel * 2
    fh = sh + bezel * 2
    out = Image.new("RGBA", (fw + pad * 2, fh + pad * 2), (0, 0, 0, 0))

    sh_layer = Image.new("RGBA", out.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh_layer, "RGBA")
    sd.rounded_rectangle((pad, pad + 18, pad + fw, pad + fh + 18), radius=int(sw * 0.115), fill=(0, 0, 0, 185))
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=24))
    out = Image.alpha_composite(out, sh_layer)

    d = ImageDraw.Draw(out, "RGBA")
    outer_r = int(sw * 0.112)
    d.rounded_rectangle((pad, pad, pad + fw, pad + fh), radius=outer_r,
                        fill=(14, 18, 30, 255), outline=(140, 165, 210, 115), width=3)

    mask = Image.new("L", (sw, sh), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((0, 0, sw, sh), radius=int(sw * 0.088), fill=255)
    out.paste(scr, (pad + bezel, pad + bezel), mask)

    cam_r = max(6, int(sw * 0.015))
    cx = pad + fw // 2
    cy = pad + bezel + int(sh * 0.018)
    d.ellipse((cx - cam_r, cy - cam_r, cx + cam_r, cy + cam_r), fill=(5, 7, 12, 255))
    return out


def make_store_screenshot(filename, kicker, title, subtitle, screen_img, accent=ACCENT, accent2=ACCENT_2):
    w, h = 1080, 1920
    bg = make_twilight_bg(w, h, accent=accent, accent2=accent2)
    bg = draw_glow_circle(bg, w // 2, 1120, 460, accent, max_alpha=65)
    bg_rgb = bg.convert("RGB")
    d = ImageDraw.Draw(bg_rgb, "RGBA")

    f_kick = font(FONT_BOLD, 24)
    kb = d.textbbox((0, 0), kicker, font=f_kick)
    kw = kb[2] - kb[0] + 54
    draw_pill(d, (w // 2 - kw // 2, 82, w // 2 + kw // 2, 134),
              fill=(*accent, 42), border=(*accent, 145), border_w=2)
    draw_centered_text(d, w // 2, 94, kicker, f_kick, accent)

    draw_centered_text(d, w // 2, 164, title, font(FONT_SERIF, 74), FG)
    draw_centered_text(d, w // 2, 260, subtitle, font(FONT_REG, 32), MUTED)

    bg = bg_rgb.convert("RGBA")
    phone = wrap_in_phone_mockup(screen_img, target_w=660)
    px = (w - phone.width) // 2
    py = 335
    bg.alpha_composite(phone, (px, py))

    out_path = os.path.join(OUT_DIR, filename)
    bg.convert("RGB").save(out_path, "PNG", optimize=True)
    print("Saved:", out_path)


def make_feature_graphic(screen_focus, screen_breath):
    w, h = 1024, 500
    bg = make_twilight_bg(w, h, accent=ACCENT, accent2=ACCENT_2)
    bg = draw_glow_circle(bg, 760, 260, 250, ACCENT, max_alpha=75)
    bg = draw_glow_circle(bg, 220, 240, 200, ACCENT_2, max_alpha=45)
    d = ImageDraw.Draw(bg, "RGBA")

    if os.path.exists(ICON_PATH):
        icon = Image.open(ICON_PATH).convert("RGBA").resize((92, 92), Image.LANCZOS)
        imask = Image.new("L", (92, 92), 0)
        ImageDraw.Draw(imask).rounded_rectangle((0, 0, 92, 92), radius=22, fill=255)
        bg.paste(icon, (64, 72), imask)
        d.rounded_rectangle((64, 72, 156, 164), radius=22, outline=(255, 255, 255, 70), width=2)

    d.text((178, 86), "FocusLock", font=font(FONT_SERIF, 54), fill=FG)
    d.text((180, 148), "STUDY & DEEP WORK TIMER", font=font(FONT_BOLD, 16), fill=ACCENT)

    d.text((64, 212), "Deep Focus.", font=font(FONT_SERIF, 48), fill=FG)
    d.text((64, 268), "Zero Distractions.", font=font(FONT_SERIF, 48), fill=ACCENT)

    pills = ["Screen Lock", "Study Music", "Breathing"]
    px = 64
    for p in pills:
        fp = font(FONT_BOLD, 19)
        pw = d.textbbox((0, 0), p, font=fp)[2] + 38
        draw_pill(d, (px, 366, px + pw, 412), fill=GLASS_FILL, border=ACCENT_BORDER, border_w=2)
        d.text((px + 19, 377), p, font=fp, fill=FG)
        px += pw + 12

    p_back = wrap_in_phone_mockup(screen_breath, target_w=205)
    p_front = wrap_in_phone_mockup(screen_focus, target_w=230)
    bg.alpha_composite(p_back, (730, 38))
    bg.alpha_composite(p_front, (560, 16))

    out_path = os.path.join(OUT_DIR, "feature-graphic-1024x500.png")
    bg.convert("RGB").save(out_path, "PNG", optimize=True)
    print("Saved:", out_path)


def ease_out_cubic(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def generate_promo_video(screen_focus, screen_lock, screen_stats):
    vw, vh = 1920, 1080
    fps = 30
    duration_sec = 30
    total_frames = fps * duration_sec
    out_mp4 = os.path.join(OUT_DIR, "focuslock-promo-video.mp4")

    m_focus = wrap_in_phone_mockup(screen_focus, target_w=420)
    m_lock = wrap_in_phone_mockup(screen_lock, target_w=420)
    m_stats = wrap_in_phone_mockup(screen_stats, target_w=420)

    breath_mockups = []
    for k in range(36):
        u = k / 35.0
        if u < 0.45:
            p_t = u / 0.45
            sc = 0.56 + 0.42 * (0.5 - 0.5 * math.cos(math.pi * p_t))
            ph, pr, sec = "INHALE", "Breathe in slowly", f"{max(1, int(4 - p_t * 3.5))}s"
        elif u < 0.62:
            sc = 0.98
            ph, pr, sec = "HOLD", "Hold softly", "2s"
        else:
            p_t = (u - 0.62) / 0.38
            sc = 0.98 - 0.42 * (0.5 - 0.5 * math.cos(math.pi * p_t))
            ph, pr, sec = "EXHALE", "Release slowly", f"{max(1, int(6 - p_t * 5.2))}s"
        breath_mockups.append(wrap_in_phone_mockup(render_screen_breathing(sc, ph, pr, sec, u), target_w=420))

    base_bg = make_twilight_bg(vw, vh, accent=ACCENT, accent2=ACCENT_2)
    base_bg_mint = make_twilight_bg(vw, vh, accent=MINT, accent2=ACCENT)

    icon_sq = None
    if os.path.exists(ICON_PATH):
        icon_sq = Image.open(ICON_PATH).convert("RGBA").resize((164, 164), Image.LANCZOS)
        imask = Image.new("L", (164, 164), 0)
        ImageDraw.Draw(imask).rounded_rectangle((0, 0, 164, 164), radius=38, fill=255)
        tmp = Image.new("RGBA", (164, 164), (0, 0, 0, 0))
        tmp.paste(icon_sq, (0, 0), imask)
        icon_sq = tmp

    cmd = [
        FFMPEG, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{vw}x{vh}", "-r", str(fps),
        "-i", "-",
        "-i", MUSIC_PATH,
        "-t", str(duration_sec),
        "-map", "0:v:0", "-map", "1:a:0",
        "-af", f"afade=t=in:st=0:d=1.5,afade=t=out:st={duration_sec-2.5}:d=2.5,volume=0.85",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        out_mp4
    ]
    print("Encoding 30s 1080p promo video with FFmpeg...")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    f_serif_xl = font(FONT_SERIF, 96)
    f_serif_lg = font(FONT_SERIF, 74)
    f_sub = font(FONT_REG, 36)
    f_kick = font(FONT_BOLD, 24)
    f_pill = font(FONT_BOLD, 26)

    def render_split_scene(bg_img, phone_img, kicker, title1, title2, desc, pills, local_t, accent=ACCENT):
        frame_rgb = bg_img.convert("RGB")
        slide = ease_out_cubic(local_t / 0.85)
        fade = min(1.0, local_t / 0.5)
        d = ImageDraw.Draw(frame_rgb, "RGBA")

        tx = 150
        y_off = int((1.0 - slide) * 45)
        kb = d.textbbox((0, 0), kicker, font=f_kick)
        kw = kb[2] - kb[0] + 48
        draw_pill(d, (tx, 230 + y_off, tx + kw, 282 + y_off),
                  fill=(*accent, int(42 * fade)), border=(*accent, int(135 * fade)), border_w=2)
        d.text((tx + 24, 243 + y_off), kicker, font=f_kick, fill=(*accent, int(255 * fade)))

        d.text((tx, 318 + y_off), title1, font=f_serif_lg, fill=(*FG, int(255 * fade)))
        d.text((tx, 404 + y_off), title2, font=f_serif_lg, fill=(*accent, int(255 * fade)))
        d.text((tx, 520 + y_off), desc, font=f_sub, fill=(*MUTED, int(245 * fade)))

        px = tx
        for p in pills:
            pw = d.textbbox((0, 0), p, font=f_pill)[2] + 48
            draw_pill(d, (px, 640 + y_off, px + pw, 702 + y_off),
                      fill=(22, 32, 58, int(215 * fade)), border=(*accent, int(125 * fade)), border_w=2)
            d.text((px + 24, 656 + y_off), p, font=f_pill, fill=(*FG, int(255 * fade)))
            px += pw + 18

        frame = frame_rgb.convert("RGBA")
        phone_x = 1210
        phone_y = int(52 + (1.0 - slide) * 90)
        frame.alpha_composite(phone_img, (phone_x, phone_y))
        return frame

    for f_idx in range(total_frames):
        t = f_idx / fps

        if t < 4.5:
            frame = base_bg.copy()
            u = ease_out_cubic(t / 1.2)
            pulse = 1.0 + 0.06 * math.sin(t * 2.4)
            cx, cy = vw // 2, vh // 2 - 40
            frame = draw_glow_circle(frame, cx, cy, int(280 * pulse), ACCENT, max_alpha=80)
            d = ImageDraw.Draw(frame, "RGBA")
            r = int(210 * pulse)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(*ACCENT, 90), width=4)
            if icon_sq:
                frame.alpha_composite(icon_sq, (cx - 82, cy - 170 + int((1 - u) * 30)))
            draw_centered_text(d, cx, cy + 25 + int((1 - u) * 30), "FocusLock", f_serif_xl, FG)
            draw_centered_text(d, cx, cy + 145 + int((1 - u) * 30),
                               "Deep Focus. Zero Distractions.", font(FONT_REG, 40), ACCENT)

        elif t < 10.5:
            frame = render_split_scene(
                base_bg, m_focus, "CALM FOCUS TIMER",
                "Set Your Session.", "Find Your Flow.",
                "Pick your study timer, play soothing ambient\nmusic, and lock away every distraction.",
                ["15–120 Min", "Ambient Sound", "Streak Tracker"],
                t - 4.5, ACCENT
            )

        elif t < 16.5:
            frame = render_split_scene(
                base_bg, m_lock, "DEEP FOCUS LOCK",
                "Silence Notifications.", "Stay Present.",
                "Do Not Disturb & full-screen lock keep social\napps away while your study music plays.",
                ["Strict DND", "App Lock", "Math Unlock"],
                t - 10.5, ACCENT
            )

        elif t < 22.5:
            lt = t - 16.5
            b_idx = min(len(breath_mockups) - 1, int((lt / 6.0) * len(breath_mockups)))
            frame = render_split_scene(
                base_bg_mint, breath_mockups[b_idx], "POST-SESSION WIND-DOWN",
                "Take a Deep Breath.", "Reset Your Mind.",
                "Optional guided breathing after every session\nwith Calm 4-2-6, Box, and 4-7-8 rhythms.",
                ["Calm 4-2-6", "Box Breath", "4-7-8 Relax"],
                lt, MINT
            )

        elif t < 26.5:
            frame = render_split_scene(
                base_bg, m_stats, "MINDFUL ANALYTICS",
                "Track Your Rhythm.", "Earn Milestones.",
                "Visualize weekly & monthly study hours,\nbuild daily streaks, and share story cards.",
                ["7 & 30-Day Charts", "Milestones", "Story Cards"],
                t - 22.5, ACCENT_2
            )

        else:
            lt = t - 26.5
            u = ease_out_cubic(lt / 0.8)
            frame = base_bg.copy()
            cx, cy = vw // 2, vh // 2 - 30
            frame = draw_glow_circle(frame, cx, cy, 310, ACCENT, max_alpha=85)
            d = ImageDraw.Draw(frame, "RGBA")
            if icon_sq:
                frame.alpha_composite(icon_sq, (cx - 82, cy - 210 + int((1 - u) * 24)))
            draw_centered_text(d, cx, cy - 16, "FocusLock", f_serif_xl, FG)
            draw_centered_text(d, cx, cy + 102, "Find your focus today.", font(FONT_REG, 40), MUTED)
            draw_pill(d, (cx - 245, cy + 185, cx + 245, cy + 265), fill=ACCENT, radius=40)
            draw_centered_text(d, cx, cy + 206, "Available on Google Play", font(FONT_BOLD, 32), (8, 12, 24))

        proc.stdin.write(frame.convert("RGB").tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        sys.exit(rc)
    print("Saved:", out_mp4)


def main():
    print("Rendering v1.0.9 phone screens...")
    s_focus = render_screen_focus(pulse=1.0, minutes=25)
    s_lock = render_screen_lock("24:18", progress=0.74)
    s_breath = render_screen_breathing(orb_scale=0.86, phase="INHALE", prompt="Breathe in slowly", sec="3s", cycle_prog=0.42)
    s_stats = render_screen_stats()
    s_awards = render_screen_awards()

    print("Generating 5 Play Store phone screenshots (1080x1920)...")
    make_store_screenshot(
        "screenshot-1-focus.png",
        "CALM FOCUS TIMER",
        "Find Your Deep Focus",
        "Set your timer, breathe, and start studying",
        s_focus, ACCENT, ACCENT_2
    )
    make_store_screenshot(
        "screenshot-2-session.png",
        "DISTRACTION-FREE LOCK",
        "Notifications Silenced",
        "Apps stay locked while study music plays",
        s_lock, ACCENT, ACCENT_2
    )
    make_store_screenshot(
        "screenshot-3-breathing.png",
        "POST-SESSION WIND-DOWN",
        "Take a Deep Breath",
        "Guided Calm, Box & 4-7-8 breathing exercises",
        s_breath, MINT, ACCENT
    )
    make_store_screenshot(
        "screenshot-4-stats.png",
        "MINDFUL ANALYTICS",
        "Track Every Focus Hour",
        "Weekly rhythm, streaks & shareable story cards",
        s_stats, ACCENT, ACCENT_2
    )
    make_store_screenshot(
        "screenshot-5-awards.png",
        "MILESTONES & REWARDS",
        "Build Daily Streaks",
        "Unlock achievements as your focus grows",
        s_awards, ACCENT_2, ACCENT
    )

    print("Generating Feature Graphic (1024x500)...")
    make_feature_graphic(s_focus, s_breath)

    print("Generating Promo Graphic Video (1920x1080, 30s)...")
    generate_promo_video(s_focus, s_lock, s_stats)
    print("All v1.0.9 Play Store assets generated successfully!")


if __name__ == "__main__":
    main()
