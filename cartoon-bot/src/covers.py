"""Designed covers: Instagram reel cover (1080x1920, grid-safe centre) + YouTube thumbnail (1280x720).
Bold high-contrast DID YOU KNOW? cover with the fact keyword prominent."""
import functools, re
from PIL import Image, ImageDraw, ImageFilter
import edu_render as E

YEL, WHITE, BLACK = (255, 225, 0), (255, 255, 255), (0, 0, 0)
_EMOJI = re.compile(r"[^\w\s\-?!.,:'&%/₹#+]", re.U)


def _text(raw, maxlen=46):
    t = _EMOJI.sub("", raw or "").strip(" -|:")
    t = re.sub(r"\s+", " ", t)
    return (t[:maxlen].rsplit(" ", 1)[0] + "…") if len(t) > maxlen else t


def _bg(size, image_path, accent):
    w, h = size
    if image_path:
        try:
            src = Image.open(image_path).convert("RGB")
            k = max(w / src.width, h / src.height)
            im = src.resize((int(src.width * k) + 1, int(src.height * k) + 1), Image.LANCZOS)
            im = im.crop(((im.width - w) // 2, (im.height - h) // 2, (im.width - w) // 2 + w, (im.height - h) // 2 + h))
            shade = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ImageDraw.Draw(shade).rectangle((0, int(h * 0.45), w, h), fill=(0, 0, 0, 150))
            return Image.alpha_composite(im.convert("RGBA"), shade.filter(ImageFilter.GaussianBlur(60))).convert("RGB")
        except Exception:
            pass
    base = E.base_gradient().resize((w, h)) if (w, h) != (E.W, E.H) else E.base_gradient().copy()
    g = E.glow_sprite(int(w * 1.1), accent, 0.5)
    base.paste(g, (w // 2 - g.width // 2, h // 3 - g.height // 2), g)
    return base


@functools.lru_cache(maxsize=32)
def _pop_thumb_bg(bg_rgb):
    grid = 46
    tw, th = 1280, 720
    base = Image.new("RGB", (tw, th), bg_rgb)
    d = ImageDraw.Draw(base, "RGBA")
    spotlight = tuple(min(255, int(c * 1.35 + 20)) for c in bg_rgb)
    for r in range(360, 40, -30):
        alpha = int(40 * (1.0 - r / 360.0))
        d.ellipse((1050 - r, 360 - r, 1050 + r, 360 + r), fill=spotlight + (alpha,))
    dark_dot = tuple(max(0, int(c * 0.70)) for c in bg_rgb) + (165,)
    cx, cy = tw / 2, th / 2
    max_dist = (cx ** 2 + cy ** 2) ** 0.5
    for row, y in enumerate(range(0, th + grid, grid)):
        shift = (grid // 2) if (row % 2 == 1) else 0
        for x in range(-grid, tw + grid, grid):
            px = x + shift
            dist = ((px - cx) ** 2 + (y - cy) ** 2) ** 0.5 / max_dist
            r = 3.5 + 5.5 * dist
            d.ellipse((px - r, y - r, px + r, y + r), fill=dark_dot)
    return base


def _pop_draw_words(d, words, cx, cy, maxw, start, hl):
    for size in range(start, 46, -4):
        f = E.font_display(size)
        sp = d.textlength(" ", font=f)
        lines, cur = [], []
        cur_w = 0.0
        for w in words:
            is_hl = w.lower().strip("?!.,") in hl
            extra = 32 if is_hl else 0
            ww = d.textlength(w, font=f) + extra
            if cur and cur_w + sp + ww > maxw:
                lines.append((cur, cur_w))
                cur, cur_w = [w], d.textlength(w, font=f) + extra
            else:
                cur.append(w)
                cur_w += (sp if len(cur) > 1 else 0) + ww
        if cur:
            lines.append((cur, cur_w))
        if len(lines) <= 3:
            break

    y0 = cy - (len(lines) - 1) * size * 0.62
    sw = 11
    for li, (ln_words, _) in enumerate(lines):
        y = y0 + li * size * 1.22
        f = E.font_display(size)
        sp = d.textlength(" ", font=f)
        word_widths = [d.textlength(w, font=f) + (32 if w.lower().strip("?!.,") in hl else 0) for w in ln_words]
        total_w = sum(word_widths) + sp * (len(ln_words) - 1)
        x = cx - total_w / 2
        for w in ln_words:
            is_hl = w.lower().strip("?!.,") in hl
            ww = d.textlength(w, font=f)
            if is_hl:
                pw = ww + 32
                ph = size * 1.14
                px0 = x
                py0 = y - ph / 2
                px1 = px0 + pw
                py1 = py0 + ph
                d.rounded_rectangle((px0 + 6, py0 + 8, px1 + 6, py1 + 8), radius=20, fill=E.POP_INK)
                d.rounded_rectangle((px0, py0, px1, py1), radius=20, fill=E.POP_YELLOW, outline=E.POP_INK, width=6)
                d.text((x + pw / 2, y), w, font=f, fill=E.POP_INK, anchor="mm")
                x += pw + sp
            else:
                d.text((x + 5, y + 6), w, font=f, fill=E.POP_INK, anchor="lm", stroke_width=sw, stroke_fill=E.POP_INK)
                d.text((x, y), w, font=f, fill=E.POP_WHITE, anchor="lm", stroke_width=sw, stroke_fill=E.POP_INK)
                x += ww + sp


def _draw_words(d, words, cx, cy, maxw, start, hl):
    for size in range(start, 40, -6):
        f = E.font(size)
        lines, cur = [], ""
        for w in words:
            trial = (cur + " " + w).strip()
            if d.textlength(trial, font=f) <= maxw or not cur:
                cur = trial
            else:
                lines.append(cur); cur = w
        lines.append(cur)
        if len(lines) <= 3:
            break
    sw = max(6, size // 11)
    y0 = cy - (len(lines) - 1) * size * 0.56
    for i, ln in enumerate(lines):
        y = y0 + i * size * 1.12
        x = cx - d.textlength(ln, font=f) / 2
        for w in ln.split(" "):
            col = YEL if w.lower().strip("?!.,") in hl else WHITE
            d.text((x, y), w, font=f, fill=col, anchor="lm", stroke_width=sw, stroke_fill=BLACK)
            x += d.textlength(w + " ", font=f)


def make(text, out_reel, out_thumb, accent=(45, 212, 191), image_path=None, emoji=None, tag=None):
    words = _text(text).upper().split()
    hl = {max(words, key=len).lower().strip("?!.,")} if words else set()       # highlight the longest word
    if E.POP:
        bg_col = accent
        if tag:
            for cat, col in E.POP_BG.items():
                if cat in tag.lower():
                    bg_col = col; break
        elif accent:
            for cat, col in E.LEVEL_COLOR.items():
                if col == accent and cat in E.POP_BG:
                    bg_col = E.POP_BG[cat]; break

        # reel cover 1080x1920 - text kept inside the centre 1080x1440 that the profile grid shows
        if image_path:
            im = _bg((1080, 1920), image_path, bg_col)
        else:
            im = E._pop_bg_tile(bg_col).crop((0, 0, 1080, 1920)).convert("RGBA")
        d = ImageDraw.Draw(im, "RGBA")
        # top tilted sticker
        pill_txt = (tag or "DID YOU KNOW?").upper()
        pf = E.font_ui(36, bold=True)
        pw = d.textlength(pill_txt, font=pf)
        top_pill = Image.new("RGBA", (int(pw + 70), 80), (0, 0, 0, 0))
        pd = ImageDraw.Draw(top_pill)
        pd.rounded_rectangle((6 + 6, 6 + 8, 6 + pw + 52 + 6, 6 + 58 + 8), radius=26, fill=E.POP_INK)
        pd.rounded_rectangle((6, 6, 6 + pw + 52, 6 + 58), radius=26, fill=E.POP_YELLOW, outline=E.POP_INK, width=6)
        pd.text((6 + (pw + 52) / 2, 6 + 29), pill_txt, font=pf, fill=E.POP_INK, anchor="mm")
        tilted_top = top_pill.rotate(-3.0, resample=Image.BILINEAR, expand=True)
        im.paste(tilted_top, (540 - tilted_top.width // 2, 320 - tilted_top.height // 2), tilted_top)

        # big emoji sticker + starburst
        if emoji and not image_path:
            E.draw_starburst(d, 540, 680, 180, 252, spikes=16, rot=0.15)
            stk = E._emoji_diecut_sticker(emoji, 380)
            if stk:
                r_stk = stk.rotate(-6.0, resample=Image.BILINEAR, expand=True)
                im.paste(r_stk, (540 - r_stk.width // 2, 680 - r_stk.height // 2), r_stk)

        # headline in Anton with key word in yellow pill (inside centre 1080x1440 grid-safe area)
        _pop_draw_words(d, words, 540, 1200, 920, 110, hl)
        im.convert("RGB").save(out_reel, quality=92)

        # YouTube thumbnail 1280x720
        if image_path:
            th = _bg((1280, 720), image_path, bg_col)
        else:
            th = _pop_thumb_bg(bg_col).copy()
        d_th = ImageDraw.Draw(th, "RGBA")
        side = bool(emoji and not image_path)
        if side:
            E.draw_starburst(d_th, 1050, 360, 130, 188, spikes=16, rot=0.15)
            stk = E._emoji_diecut_sticker(emoji, 260)
            if stk:
                r_stk = stk.rotate(-6.0, resample=Image.BILINEAR, expand=True)
                th.paste(r_stk, (1050 - r_stk.width // 2, 360 - r_stk.height // 2), r_stk)
            pill_txt = (tag or "DID YOU KNOW?").upper()
            pf = E.font_ui(32, bold=True)
            pw = d_th.textlength(pill_txt, font=pf)
            top_pill = Image.new("RGBA", (int(pw + 60), 72), (0, 0, 0, 0))
            pd = ImageDraw.Draw(top_pill)
            pd.rounded_rectangle((4 + 5, 4 + 7, 4 + pw + 44 + 5, 4 + 52 + 7), radius=22, fill=E.POP_INK)
            pd.rounded_rectangle((4, 4, 4 + pw + 44, 4 + 52), radius=22, fill=E.POP_YELLOW, outline=E.POP_INK, width=5)
            pd.text((4 + (pw + 44) / 2, 4 + 26), pill_txt, font=pf, fill=E.POP_INK, anchor="mm")
            tilted_top = top_pill.rotate(-2.5, resample=Image.BILINEAR, expand=True)
            th.paste(tilted_top, (310 - tilted_top.width // 2, 100 - tilted_top.height // 2), tilted_top)
            _pop_draw_words(d_th, words, 450, 420, 780, 92, hl)
        else:
            pill_txt = (tag or "DID YOU KNOW?").upper()
            pf = E.font_ui(34, bold=True)
            pw = d_th.textlength(pill_txt, font=pf)
            top_pill = Image.new("RGBA", (int(pw + 60), 72), (0, 0, 0, 0))
            pd = ImageDraw.Draw(top_pill)
            pd.rounded_rectangle((4 + 5, 4 + 7, 4 + pw + 44 + 5, 4 + 52 + 7), radius=22, fill=E.POP_INK)
            pd.rounded_rectangle((4, 4, 4 + pw + 44, 4 + 52), radius=22, fill=E.POP_YELLOW, outline=E.POP_INK, width=5)
            pd.text((4 + (pw + 44) / 2, 4 + 26), pill_txt, font=pf, fill=E.POP_INK, anchor="mm")
            tilted_top = top_pill.rotate(-2.5, resample=Image.BILINEAR, expand=True)
            th.paste(tilted_top, (640 - tilted_top.width // 2, 100 - tilted_top.height // 2), tilted_top)
            _pop_draw_words(d_th, words, 640, 420, 1100, 104, hl)
        th.convert("RGB").save(out_thumb, quality=92)
        return out_reel, out_thumb

    # reel cover 1080x1920 - text kept inside the centre 1080x1440 that the profile grid shows
    im = _bg((1080, 1920), image_path, accent)
    d = ImageDraw.Draw(im, "RGBA")
    if emoji and not image_path:
        e = E.emoji_img(emoji, 300)
        if e:
            im.paste(e, (540 - e.width // 2, 520 - e.height // 2), e)
    if tag:
        f = E.font(44); tw = d.textlength(tag, font=f)
        d.rounded_rectangle((540 - tw / 2 - 30, 300, 540 + tw / 2 + 30, 370), 35, fill=accent + (240,))
        d.text((540, 335), tag, font=f, fill=(12, 14, 34), anchor="mm")
    pill = "DID YOU KNOW?"
    pf = E.font(52)
    pw = d.textlength(pill, font=pf)
    d.rounded_rectangle((540-pw/2-34, 250, 540+pw/2+34, 340), 28, fill=(255, 214, 10, 245))
    d.text((540, 295), pill, font=pf, fill=(12, 14, 34), anchor="mm")
    _draw_words(d, words, 540, 1150, 960, 120, hl)
    im.save(out_reel, quality=92)
    # YouTube thumbnail 1280x720
    th = _bg((1280, 720), image_path, accent)
    d = ImageDraw.Draw(th, "RGBA")
    if emoji and not image_path:
        e = E.emoji_img(emoji, 220)
        if e:
            th.paste(e, (1110 - e.width // 2, 360 - e.height // 2), e)
    side = bool(emoji and not image_path)
    d.rounded_rectangle((80, 70, 620, 145), 24, fill=(255, 214, 10))
    d.text((350, 108), "DID YOU KNOW?", font=E.font(42), fill=(12, 14, 34), anchor="mm")
    _draw_words(d, words, 500 if side else 640, 420, 820 if side else 1080, 110, hl)
    th.save(out_thumb, quality=92)
    return out_reel, out_thumb
