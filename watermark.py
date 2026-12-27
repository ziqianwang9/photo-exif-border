# -*- coding: utf-8 -*-
"""
照片 EXIF 信息边框 —— 一键给照片底部加白边 + 签名 + 拍摄参数。

- 读照片 EXIF（机型 / 焦段 / 光圈 / 快门 / ISO / 镜头 / 日期）
- 底部拼白边，三段式排版：左侧签名 PNG / 中间参数行 / 右侧日期与地点
- 所有字段可选，缺失字段自动隐藏（不留多余分隔符）
- 保留原图 EXIF，原图不动，输出加 _wm 后缀
- 依赖：Pillow（HPND 许可），字体：思源黑体（SIL OFL 许可）

用法：
    python watermark.py "照片1.jpg" "照片2.jpg" ...
    python watermark.py "照片文件夹"
    python watermark.py              # 不传参数则处理本脚本同目录的 待处理照片 文件夹
"""

import os
import sys
import json
import re
from fractions import Fraction
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ExifTags

# 打包成 exe 后，配置/字体/签名都放在 exe 所在目录，方便观众直接改
if getattr(sys, "frozen", False):
    ROOT = os.path.dirname(os.path.abspath(sys.executable))
else:
    ROOT = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(ROOT, "config.json")
FONTS_DIR = os.path.join(ROOT, "fonts")
FONT_SANS = os.path.join(FONTS_DIR, "NotoSansSC-Regular.otf")
FONT_SANS_MED = os.path.join(FONTS_DIR, "NotoSansSC-Medium.otf")
FONT_SANS_BOLD = os.path.join(FONTS_DIR, "NotoSansSC-Bold.otf")
FONT_SERIF = os.path.join(FONTS_DIR, "NotoSerifSC-VF.ttf")
FONT_ALIASES = {
    "sans": FONT_SANS,
    "黑体": FONT_SANS,
    "regular": FONT_SANS,
    "medium": FONT_SANS_MED,
    "bold": FONT_SANS_BOLD,
    "serif": FONT_SERIF,
    "宋体": FONT_SERIF,
}


def resolve_font(name, default=FONT_SANS):
    """字体名 -> 路径；支持别名 sans/黑体、serif/宋体，或直接传文件名"""
    if not name:
        return default
    if name in FONT_ALIASES:
        return FONT_ALIASES[name]
    p = os.path.join(FONTS_DIR, name)
    return p if os.path.isfile(p) else default


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def fmt_shutter(v):
    """曝光时间 -> 1/125s 或 1.5s"""
    try:
        s = float(v)
        if s <= 0:
            return ""
        if s >= 1:
            return f"{s:.1f}s".rstrip("0").rstrip(".") + "s" if s != int(s) else f"{int(s)}s"
        frac = Fraction(s).limit_denominator(8000)
        return f"1/{frac.denominator}s" if frac.numerator == 1 else f"{s:.3f}s"
    except Exception:
        return ""


def fmt_aperture(v):
    try:
        return f"f/{float(v):g}"
    except Exception:
        return ""


def fmt_focal(v):
    try:
        return f"{float(v):g}mm"
    except Exception:
        return ""


def fmt_date(v):
    """2026:11:11 11:59:24 -> 2026.11.11"""
    if not v:
        return ""
    return str(v).split(" ")[0].replace(":", ".")


# ---------------------------------------------------------------- 滤镜名（Nolan 插件 filter_log）
# Nolan ZVE10-Plugin 的「滤镜记录」模块默认会把每张照片用的滤镜写到 SD 卡：
#   ZVP/filter_log.csv（UTF-8 CSV）：file,path,slot,short_name,look_name,strength_pct,...
# slot=0 表示原厂 STOCK（没用滤镜）；look_name 是滤镜名（如胶片名）。
# 相机备份工具导入时会把它合并到备份根目录的 _滤镜日志.csv。
_FILTER_CACHE = {}


def _read_filter_csv(path):
    """读一个 filter_log.csv / _滤镜日志.csv，返回 {文件名小写: 滤镜名}（无滤镜记空串）"""
    key = os.path.normcase(os.path.abspath(path))
    try:
        st = os.stat(path)
        ck = (st.st_mtime_ns, st.st_size)
        if key in _FILTER_CACHE and _FILTER_CACHE[key][0] == ck:
            return _FILTER_CACHE[key][1]
    except Exception:
        return {}
    out = {}
    try:
        import csv
        with open(path, "r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                fname = (row.get("file") or "").strip().lower()
                if not fname:
                    p = (row.get("path") or "").replace("\\", "/")
                    fname = p.rsplit("/", 1)[-1].strip().lower()
                if not fname:
                    continue
                try:
                    slot = int((row.get("slot") or "0").strip() or 0)
                except Exception:
                    slot = 0
                name = (row.get("look_name") or "").strip() or (row.get("short_name") or "").strip()
                if slot <= 0 or not name or name.lower() == "stock":
                    out[fname] = ""
                else:
                    out[fname] = name
    except Exception:
        pass
    _FILTER_CACHE[key] = ((st.st_mtime_ns, st.st_size), out)
    return out


def lookup_filter_name(photo_path, cfg=None):
    """按文件名从滤镜日志里查滤镜名；查不到/原厂无滤镜返回空串"""
    cfg = cfg or {}
    base = os.path.basename(photo_path).lower()
    cands = []
    fl = (cfg.get("filter_log") or "").strip()
    if fl:
        cands.append(fl if os.path.isabs(fl) else os.path.join(ROOT, fl))
    # 照片同目录 → 逐级上级目录（最多 4 层，可命中备份根目录 _滤镜日志.csv）→ 工具目录
    cur = os.path.dirname(os.path.abspath(photo_path))
    for _ in range(5):
        cands.append(os.path.join(cur, "filter_log.csv"))
        cands.append(os.path.join(cur, "_滤镜日志.csv"))
        cands.append(os.path.join(cur, "ZVP", "filter_log.csv"))
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    cands.append(os.path.join(ROOT, "filter_log.csv"))
    cands.append(os.path.join(ROOT, "_滤镜日志.csv"))

    seen = set()
    files = []
    for c in cands:
        k = os.path.normcase(os.path.abspath(c))
        if k in seen:
            continue
        if os.path.isfile(c):
            seen.add(k)
            files.append(c)
    merged = {}
    for f in reversed(files):      # 越靠前优先级越高，最后写入覆盖
        merged.update(_read_filter_csv(f))
    return merged.get(base, "")


def read_exif(path):
    """返回标准化字段字典"""
    out = {}
    try:
        im = Image.open(path)
        ex = im.getexif()
        if not ex:
            return out
        tags = ExifTags.TAGS
        sub = {}
        try:
            sub = ex.get_ifd(ExifTags.IFD.Exif)
        except Exception:
            pass

        def get(name):
            for d in (sub, ex):
                for k, v in d.items():
                    if tags.get(k, k) == name:
                        return v
            return None

        make = (get("Make") or "").strip()
        model = (get("Model") or "").strip()
        # 去掉机型里重复的厂商名（如 "SONY ZV-E10" -> "ZV-E10"）
        if model and make and model.upper().startswith(make.upper()):
            model = model[len(make):].strip()
        out["camera"] = model or make
        out["lens"] = (get("LensModel") or "").strip()
        out["focal"] = fmt_focal(get("FocalLength"))
        out["aperture"] = fmt_aperture(get("FNumber"))
        out["shutter"] = fmt_shutter(get("ExposureTime"))
        iso = get("ISOSpeedRatings") or get("PhotographicSensitivity")
        out["iso"] = f"ISO {iso}" if iso else ""
        out["date"] = fmt_date(get("DateTimeOriginal") or get("DateTime"))
        # 原始 EXIF bytes，用于写回
        try:
            out["_exif_bytes"] = ex.tobytes()
        except Exception:
            out["_exif_bytes"] = None
    except Exception:
        pass
    return out


def hex_to_rgb(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def load_signature(path, max_h):
    """加载签名 PNG，按高度等比缩放；返回 RGBA 或 None"""
    if not path:
        return None
    full = path if os.path.isabs(path) else os.path.join(ROOT, path)
    if not os.path.isfile(full):
        return None
    try:
        sig = Image.open(full).convert("RGBA")
        if sig.height > max_h:
            ratio = max_h / sig.height
            sig = sig.resize((max(1, int(sig.width * ratio)), max_h), Image.LANCZOS)
        return sig
    except Exception:
        return None


PRESETS = ("classic", "corner", "minimal", "film", "seal", "single")
POSITIONS = ("br", "bl", "tr", "tl")
BORDER_STYLES = ("solid", "thin", "double", "film", "polaroid", "corner", "none")


def render_image(path, cfg):
    """渲染水印后的整图，返回 (canvas, info)，不落盘（供预览复用）。"""
    fields = cfg.get("fields", {})
    style = cfg.get("style", {})
    info = read_exif(path)
    # 滤镜名（来自 Nolan 插件 filter_log.csv / 备份根 _滤镜日志.csv；没有记录自动隐藏）
    info["filter"] = lookup_filter_name(path, cfg)

    im = Image.open(path)
    try:
        from PIL import ImageOps
        im = ImageOps.exif_transpose(im)
    except Exception:
        pass
    # 摆正后把 Orientation 归 1，避免看图软件二次旋转
    try:
        exif_out = im.getexif()
        if 274 in exif_out:
            exif_out[274] = 1
        info["_exif_bytes"] = exif_out.tobytes()
    except Exception:
        pass
    im = im.convert("RGB")
    w, h = im.size

    border_ratio = float(style.get("border_ratio", 0.11))
    bh = max(90, int(w * border_ratio))
    pad = int(bh * 0.14)
    bg = hex_to_rgb(style.get("bg_color", "#FFFFFF"))
    text_col = hex_to_rgb(style.get("text_color", "#1A1A1A"))
    sub_col = hex_to_rgb(style.get("sub_color", "#888888"))
    border_mode = str(style.get("border_mode", "extend")).lower()
    preset = str(style.get("preset", "")).lower()
    if preset not in PRESETS:
        preset = "corner" if border_mode == "none" else "classic"
    position = str(style.get("position", "br")).lower()
    if position not in POSITIONS:
        position = "br"
    border_style = str(style.get("border_style", "")).lower()
    if border_style not in BORDER_STYLES:
        border_style = "film" if preset == "film" else "solid"

    fs = max(16, int(w * float(style.get("font_size_ratio", 0.018))))
    font_main = ImageFont.truetype(resolve_font(style.get("font_main", "sans")), fs)
    font_sub = ImageFont.truetype(resolve_font(style.get("font_sub", "sans")), max(12, int(fs * 0.72)))

    # 参数行（智能缺项降级）
    params = []
    if fields.get("camera", True) and info.get("camera"):
        params.append(info["camera"])
    if fields.get("focal", True) and info.get("focal"):
        params.append(info["focal"])
    if fields.get("aperture", True) and info.get("aperture"):
        params.append(info["aperture"])
    if fields.get("shutter", True) and info.get("shutter"):
        params.append(info["shutter"])
    if fields.get("iso", True) and info.get("iso"):
        params.append(info["iso"])
    param_line = "   |   ".join(params)

    right_parts = []
    if fields.get("date", True) and info.get("date"):
        right_parts.append(info["date"])
    loc = (fields.get("location") or "").strip()
    if loc:
        right_parts.append(loc)
    right_line = "   ·   ".join(right_parts)

    lens_line = info.get("lens", "") if fields.get("lens", False) else ""
    filter_line = info.get("filter", "") if fields.get("filter", True) else ""
    sub_line = "   ·   ".join([x for x in (lens_line, filter_line) if x])

    sig = load_signature(cfg.get("signature_png", ""), int(bh * 0.62))

    # ── 画布与边框：border_style 独立控制，和 preset 自由组合 ────────
    fx = fy = 0
    on_band = False
    cy = 0
    frame = max(28, int(w * 0.02))
    inner_pad = max(18, int(w * 0.015))

    if preset == "classic" and border_style == "solid":
        # 经典底部白边三段式（v1.4 行为原样保留）
        if border_mode == "overlay":
            canvas = im.copy()
            draw = ImageDraw.Draw(canvas)
            draw.rectangle((0, h - bh, w, h), fill=bg)
            cy = h - bh // 2
        elif border_mode == "none":
            canvas = im.copy()
            draw = ImageDraw.Draw(canvas)
            cy = h - bh // 2
        else:
            canvas = Image.new("RGB", (w, h + bh), bg)
            canvas.paste(im, (0, 0))
            draw = ImageDraw.Draw(canvas)
            cy = h + bh // 2
        on_band = (border_mode != "none")
        pad = int(bh * 0.14)
    elif border_style == "polaroid":
        band = max(90, int(w * 0.11))
        canvas = Image.new("RGB", (w + frame * 2, h + frame * 2 + band), bg)
        canvas.paste(im, (frame, frame))
        draw = ImageDraw.Draw(canvas)
        fx, fy = frame, frame
        cy = h + band // 2
        on_band = True
        pad = inner_pad
    else:
        canvas = im.copy()
        draw = ImageDraw.Draw(canvas)
        pad = int(bh * 0.14)
        # classic 排布配非纯色边框时，三段式文字仍落在画面底部安全区
        cy = h - bh // 2
        if border_style == "solid":
            canvas = Image.new("RGB", (w + frame * 2, h + frame * 2), bg)
            canvas.paste(im, (frame, frame))
            draw = ImageDraw.Draw(canvas)
            fx, fy = frame, frame
            pad = inner_pad
        elif border_style == "film":
            canvas = Image.new("RGB", (w + frame * 2, h + frame * 2), bg)
            canvas.paste(im, (frame, frame))
            draw = ImageDraw.Draw(canvas)
            draw.rectangle((frame - 1, frame - 1, frame + w, frame + h), outline=(215, 215, 215), width=1)
            hole_w = max(4, frame // 5)
            hole_h = max(8, frame // 3)
            for yy in range(frame + hole_h, frame + h - hole_h, hole_h * 2):
                draw.rectangle((frame // 2 - hole_w // 2, yy,
                                frame // 2 + hole_w // 2, yy + hole_h), fill=(205, 205, 205))
            fx, fy = frame, frame
            pad = inner_pad
        elif border_style in ("thin", "double"):
            inset = max(8, int(w * 0.008))
            draw.rectangle((inset, inset, w - inset, h - inset), outline=bg, width=2)
            if border_style == "double":
                d2 = inset + max(6, int(w * 0.004))
                draw.rectangle((d2, d2, w - d2, h - d2), outline=bg, width=1)
        elif border_style == "corner":
            inset = max(8, int(w * 0.008))
            ln = max(24, int(w * 0.035))
            for cx0, cy0, dx, dy in ((inset, inset, 1, 1), (w - inset, inset, -1, 1),
                                     (inset, h - inset, 1, -1), (w - inset, h - inset, -1, -1)):
                draw.line((cx0, cy0, cx0 + dx * ln, cy0), fill=bg, width=2)
                draw.line((cx0, cy0, cx0, cy0 + dy * ln), fill=bg, width=2)

    def put_text(xy, txt, fnt, fill, anchor):
        if on_band:
            draw.text((xy[0] + fx, xy[1] + fy), txt, font=fnt, fill=fill, anchor=anchor)
        else:
            outline = (24, 24, 24) if sum(fill) > 384 else (245, 245, 245)
            draw.text((xy[0] + fx, xy[1] + fy), txt, font=fnt, fill=fill,
                      anchor=anchor, stroke_width=2, stroke_fill=outline)

    # 底边浅色时自动用深色字，避免白边配白字看不见
    band_text = (26, 26, 26) if (on_band and sum(bg) > 384 and sum(text_col) > 384) else text_col
    band_sub = (110, 110, 110) if (on_band and sum(bg) > 384 and sum(sub_col) > 384) else sub_col

    # 三段式排布（经典白边 / 拍立得底边 / 直接印在画面底部）
    if preset == "classic" or border_style == "polaroid":
        x = pad
        if sig:
            canvas.paste(sig, (x + fx, cy - sig.height // 2 + fy), sig)
            x += sig.width + int(pad * 1.2)
        if param_line:
            if sub_line:
                put_text((x, cy - fs * 0.72), param_line, font_main, band_text, "lm")
                put_text((x, cy + fs * 0.55), sub_line, font_sub, band_sub, "lm")
            else:
                put_text((x, cy), param_line, font_main, band_text, "lm")
        if right_line:
            put_text((w - pad, cy), right_line, font_sub, band_sub, "rm")
        return canvas, info

    W, H = w, h
    is_right = position in ("br", "tr")
    is_top = position in ("tr", "tl")
    anchor = "rm" if is_right else "lm"
    x = (W - pad) if is_right else pad
    # 留出足够的上下安全边距：双行 / 细线 / Logo 都不会压出画面边缘
    y = (pad + fs * 2.4) if is_top else (H - pad - fs * 1.6)

    if preset == "film" and border_style == "film":
        put_text((pad, H - pad), param_line or right_line, font_main, text_col, "lm")
        m = re.search(r"(\d{3,4})", Path(path).stem)
        put_text((W - pad, pad), (m.group(1) + "A") if m else "36A", font_sub, sub_col, "rm")
        return canvas, info

    if preset == "single":
        put_text((x, y), param_line or right_line, font_sub, text_col, anchor)
        return canvas, info

    if preset in ("corner", "film"):
        lines = [t for t in (param_line, "   ·   ".join([s for s in (sub_line, right_line) if s])) if t]
        if lines:
            y0 = y - fs * (0.6 if len(lines) > 1 else 0)
            put_text((x, y0), lines[0], font_main, text_col, anchor)
            if len(lines) > 1:
                put_text((x, y + fs * 0.65), lines[1], font_sub, sub_col, anchor)
        return canvas, info

    if preset == "minimal":
        line_w = int(W * 0.13)
        lx0 = x - line_w if is_right else x
        ly = y - fs * 1.5 if is_top else y - fs * 1.6
        draw.line((lx0 + fx, ly + fy, lx0 + line_w + fx, ly + fy),
                  fill=(24, 24, 24) if sum(text_col) > 384 else (245, 245, 245), width=2)
        if sig:
            thumb_h = max(16, int(fs * 0.95))
            ratio = thumb_h / max(1, sig.height)
            sig_small = sig.resize((max(1, int(sig.width * ratio)), thumb_h), Image.LANCZOS)
            sx = int(x - sig_small.width) if is_right else x
            sy = int(ly - sig_small.height - fs * 0.25)
            canvas.paste(sig_small, (sx + fx, sy + fy), sig_small)
        put_text((x, y), param_line or right_line, font_sub, text_col, anchor)
        return canvas, info

    if preset == "seal":
        seal_sz = max(30, int(fs * 1.9))
        seal_fill = (178, 46, 38)
        seal_font = ImageFont.truetype(resolve_font("serif"), max(12, int(seal_sz * 0.38)))
        sx = int(x - seal_sz) if is_right else x
        sy = int(y - seal_sz // 2)
        draw.rectangle((sx + fx, sy + fy, sx + seal_sz + fx, sy + seal_sz + fy), fill=seal_fill)
        draw.text((sx + seal_sz * 0.5 + fx, sy + seal_sz * 0.28 + fy), "日",
                  font=seal_font, fill=(255, 255, 255), anchor="mm")
        draw.text((sx + seal_sz * 0.5 + fx, sy + seal_sz * 0.72 + fy), "常",
                  font=seal_font, fill=(255, 255, 255), anchor="mm")
        tx = (sx - fs * 0.4) if is_right else (sx + seal_sz + fs * 0.4)
        text_anchor = "rm" if is_right else "lm"
        if param_line:
            put_text((tx, y - fs * 0.55), param_line, font_main, text_col, text_anchor)
        if sub_line or right_line:
            put_text((tx, y + fs * 0.6), "   ·   ".join([s for s in (sub_line, right_line) if s]),
                     font_sub, sub_col, text_anchor)
        return canvas, info

    return canvas, info


def process_image(path, cfg):
    canvas, info = render_image(path, cfg)
    style = cfg.get("style", {})
    # 输出
    suffix = style.get("suffix", "_wm")
    base, ext = os.path.splitext(path)
    out = base + suffix + (ext if ext.lower() in (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff") else ".jpg")
    # 固定最高质量 100 + 4:4:4：不替摄影佬砍画质，体积只比原图略大。
    # 原图始终不动，成片是另存的 _wm 副本。
    try:
        q = int(style.get("export_quality", 100))
    except (TypeError, ValueError):
        q = 100
    q = max(75, min(100, q))
    save_kwargs = {"quality": q, "subsampling": 0}
    if info.get("_exif_bytes"):
        save_kwargs["exif"] = info["_exif_bytes"]
    if out.lower().endswith(".png"):
        save_kwargs.pop("quality", None)
        save_kwargs.pop("subsampling", None)
        if info.get("_exif_bytes"):
            save_kwargs["pnginfo"] = None  # PNG 不写 EXIF，避免报错
    canvas.save(out, **save_kwargs)
    return out


def collect_files(args):
    files = []
    for a in args:
        if os.path.isdir(a):
            for fn in sorted(os.listdir(a)):
                if fn.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff")) and not fn.endswith("_wm.jpg"):
                    files.append(os.path.join(a, fn))
        elif os.path.isfile(a):
            files.append(a)
    return files


def main():
    args = sys.argv[1:]
    if "--settings" in args:
        # 打开图形设置界面；打包成 exe 时把多余的黑窗口藏掉
        try:
            if getattr(sys, "frozen", False):
                import ctypes
                hwnd = ctypes.windll.kernel32.GetConsoleWindow()
                if hwnd:
                    ctypes.windll.user32.ShowWindow(hwnd, 0)
        except Exception:
            pass
        import settings_ui
        settings_ui.open_settings(sys.modules[__name__])
        return
    cfg = load_config()
    if not args:
        args = [os.path.join(ROOT, "待处理照片")]
    files = collect_files(args)
    if not files:
        print("没有找到照片。把照片拖到本脚本上，或放进「待处理照片」文件夹。")
        return
    ok = 0
    for f in files:
        try:
            out = process_image(f, cfg)
            print(f"OK  {os.path.basename(f)} -> {os.path.basename(out)}")
            ok += 1
        except Exception as e:
            print(f"FAIL {os.path.basename(f)}: {e}")
    print(f"完成 {ok}/{len(files)}")


if __name__ == "__main__":
    main()
