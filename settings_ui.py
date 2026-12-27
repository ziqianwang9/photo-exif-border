# -*- coding: utf-8 -*-
"""照片 EXIF 信息边框 —— 图形设置界面（tkinter，Python 自带，无额外依赖）"""

import os
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
from PIL import Image, ImageTk

FONT_CHOICES = [
    ("黑体 · 常规", "sans"),
    ("黑体 · 中粗", "medium"),
    ("黑体 · 粗体", "bold"),
    ("宋体", "serif"),
]
FIELD_LABELS = [
    ("camera", "机型"),
    ("lens", "镜头"),
    ("focal", "焦段"),
    ("aperture", "光圈"),
    ("shutter", "快门"),
    ("iso", "ISO"),
    ("date", "日期"),
    ("filter", "滤镜名"),
]


def open_settings(wm):
    cfg = wm.load_config()
    fields = cfg.get("fields", {})
    style = cfg.get("style", {})

    root = tk.Tk()
    root.title("照片加信息边框 · 设置")
    root.resizable(False, False)

    pad = {"padx": 8, "pady": 4}

    # ---------- 签名 ----------
    sig_frame = ttk.LabelFrame(root, text="签名（透明底 PNG，留空不显示）")
    sig_frame.pack(fill="x", padx=12, pady=(12, 6))
    sig_var = tk.StringVar(value=cfg.get("signature_png", ""))

    def pick_sig():
        f = filedialog.askopenfilename(
            title="选择签名 PNG",
            filetypes=[("PNG 图片", "*.png"), ("所有图片", "*.png *.webp *.tif *.tiff")],
        )
        if f:
            # 若在工具目录内，保存相对路径，方便整个文件夹拷走
            try:
                rel = os.path.relpath(f, wm.ROOT)
                if not rel.startswith(".."):
                    f = rel.replace("\\", "/")
            except Exception:
                pass
            sig_var.set(f)

    ttk.Entry(sig_frame, textvariable=sig_var, width=52).pack(side="left", padx=6, pady=6)
    ttk.Button(sig_frame, text="选择…", command=pick_sig).pack(side="left", padx=2)
    ttk.Button(sig_frame, text="清除", command=lambda: sig_var.set("")).pack(side="left", padx=2)

    # ---------- 显示字段 ----------
    fld_frame = ttk.LabelFrame(root, text="要显示的字段（可多选，照片没有的自动隐藏；滤镜名来自 Nolan 插件 filter_log.csv）")
    fld_frame.pack(fill="x", padx=12, pady=6)
    fvars = {}
    row = ttk.Frame(fld_frame)
    row.pack(fill="x", padx=6, pady=6)
    for i, (key, label) in enumerate(FIELD_LABELS):
        v = tk.BooleanVar(value=bool(fields.get(key, True)))
        fvars[key] = v
        ttk.Checkbutton(row, text=label, variable=v).grid(row=0, column=i, padx=6, sticky="w")

    loc_row = ttk.Frame(fld_frame)
    loc_row.pack(fill="x", padx=6, pady=(0, 8))
    ttk.Label(loc_row, text="自定义地点：").pack(side="left")
    loc_var = tk.StringVar(value=fields.get("location", "") or "")
    ttk.Entry(loc_row, textvariable=loc_var, width=42).pack(side="left")
    ttk.Label(loc_row, text="（留空不显示，如：杭州 · 西湖）", foreground="#888").pack(side="left", padx=6)

    # ---------- 样式 ----------
    st_frame = ttk.LabelFrame(root, text="样式")
    st_frame.pack(fill="x", padx=12, pady=6)

    def font_label(val):
        for lab, v in FONT_CHOICES:
            if v == val:
                return lab
        return FONT_CHOICES[0][0]

    fm_var = tk.StringVar(value=font_label(style.get("font_main", "sans")))
    fs_var = tk.StringVar(value=font_label(style.get("font_sub", "sans")))
    r1 = ttk.Frame(st_frame); r1.pack(fill="x", padx=6, pady=4)
    ttk.Label(r1, text="主字体（参数行）：").pack(side="left")
    ttk.Combobox(r1, textvariable=fm_var, values=[x[0] for x in FONT_CHOICES], state="readonly", width=14).pack(side="left", padx=(0, 18))
    ttk.Label(r1, text="辅助字体（镜头/日期）：").pack(side="left")
    ttk.Combobox(r1, textvariable=fs_var, values=[x[0] for x in FONT_CHOICES], state="readonly", width=14).pack(side="left")

    r2 = ttk.Frame(st_frame); r2.pack(fill="x", padx=6, pady=4)
    br_var = tk.DoubleVar(value=float(style.get("border_ratio", 0.11)))
    fr_var = tk.DoubleVar(value=float(style.get("font_size_ratio", 0.018)))
    ttk.Label(r2, text="白边高度：").pack(side="left")
    br_lbl = ttk.Label(r2, width=6, text=f"{br_var.get()*100:.1f}%")
    ttk.Scale(r2, from_=0.05, to=0.20, variable=br_var, length=150,
              command=lambda v: br_lbl.config(text=f"{float(v)*100:.1f}%")).pack(side="left")
    br_lbl.pack(side="left", padx=(2, 18))
    ttk.Label(r2, text="字号：").pack(side="left")
    fr_lbl = ttk.Label(r2, width=6, text=f"{fr_var.get()*100:.2f}%")
    ttk.Scale(r2, from_=0.010, to=0.030, variable=fr_var, length=150,
              command=lambda v: fr_lbl.config(text=f"{float(v)*100:.2f}%")).pack(side="left")
    fr_lbl.pack(side="left", padx=2)

    r3 = ttk.Frame(st_frame); r3.pack(fill="x", padx=6, pady=4)
    col_vars = {}
    for key, label in [("bg_color", "背景色"), ("text_color", "文字色"), ("sub_color", "辅助色")]:
        cv = tk.StringVar(value=style.get(key, "#FFFFFF" if key == "bg_color" else "#1A1A1A" if key == "text_color" else "#888888"))
        col_vars[key] = cv
        ttk.Label(r3, text=label + "：").pack(side="left")
        sw = tk.Label(r3, width=3, relief="solid", bg=cv.get())
        ttk.Entry(r3, textvariable=cv, width=8).pack(side="left")
        def make_pick(var, swatch):
            def pick():
                c = colorchooser.askcolor(color=var.get())
                if c and c[1]:
                    var.set(c[1].upper())
                    swatch.config(bg=c[1])
            return pick
        ttk.Button(r3, text="…", width=2, command=make_pick(cv, sw)).pack(side="left", padx=(0, 10))
        sw.pack(side="left", padx=(0, 8))
        cv.trace_add("write", lambda *a, var=cv, swatch=sw: swatch.config(bg=var.get()))

    PRESET_CHOICES = [
        ("底部白边三段式（经典）", "classic"),
        ("双行叠印", "corner"),
        ("极简细线角标", "minimal"),
        ("胶片帧号", "film"),
        ("竖排印章 + 参数", "seal"),
        ("单行纯参数", "single"),
    ]
    POS_CHOICES = [
        ("右下角", "br"), ("左下角", "bl"), ("右上角", "tr"), ("左上角", "tl"),
    ]
    BM_CHOICES = [
        ("加在底部下方 · 整图变高", "extend"),
        ("覆盖照片底部 · 分辨率不变", "overlay"),
    ]
    BORDER_CHOICES = [
        ("纯色边框（经典）", "solid"),
        ("四周细线框", "thin"),
        ("双细线框", "double"),
        ("胶片齿孔边框", "film"),
        ("拍立得宽底边", "polaroid"),
        ("四角取景框", "corner"),
        ("无边框", "none"),
    ]
    def choice_label(choices, val, default=None):
        for lab, v in choices:
            if v == val:
                return lab
        return default or choices[0][0]
    def choice_value(choices, lab):
        return next(v for l, v in choices if l == lab)

    preset_val = str(style.get("preset", "corner" if str(style.get("border_mode", "")).lower() == "none" else "classic"))
    bs_default = "film" if preset_val == "film" else "solid"
    bs_val = str(style.get("border_style", bs_default))
    preset_var = tk.StringVar(value=choice_label(PRESET_CHOICES, preset_val))
    bs_var = tk.StringVar(value=choice_label(BORDER_CHOICES, bs_val))
    pos_var = tk.StringVar(value=choice_label(POS_CHOICES, style.get("position", "br")))
    bm_var = tk.StringVar(value=choice_label(BM_CHOICES, style.get("border_mode", "extend")))

    pr_row = ttk.Frame(st_frame); pr_row.pack(fill="x", padx=6, pady=4)
    ttk.Label(pr_row, text="水印样式：").pack(side="left")
    pr_combo = ttk.Combobox(pr_row, textvariable=preset_var, values=[x[0] for x in PRESET_CHOICES],
                            state="readonly", width=26)
    pr_combo.pack(side="left")

    bs_row = ttk.Frame(st_frame); bs_row.pack(fill="x", padx=6, pady=2)
    ttk.Label(bs_row, text="边框样式：").pack(side="left")
    bs_combo = ttk.Combobox(bs_row, textvariable=bs_var, values=[x[0] for x in BORDER_CHOICES],
                            state="readonly", width=26)
    bs_combo.pack(side="left")
    ttk.Label(bs_row, text="（颜色用上方「背景色」）", foreground="#888").pack(side="left", padx=6)

    bm_row = ttk.Frame(st_frame); bm_row.pack(fill="x", padx=6, pady=2)
    ttk.Label(bm_row, text="白边方式（仅经典）：").pack(side="left")
    bm_combo = ttk.Combobox(bm_row, textvariable=bm_var, values=[x[0] for x in BM_CHOICES],
                            state="readonly", width=28)
    bm_combo.pack(side="left")

    pos_row = ttk.Frame(st_frame); pos_row.pack(fill="x", padx=6, pady=2)
    ttk.Label(pos_row, text="水印位置（直接印类）：").pack(side="left")
    pos_combo = ttk.Combobox(pos_row, textvariable=pos_var, values=[x[0] for x in POS_CHOICES],
                             state="readonly", width=12)
    pos_combo.pack(side="left")
    ttk.Label(pos_row, text="（胶片齿孔边框固定左下参数 / 右上帧号）", foreground="#888").pack(side="left", padx=6)

    tc_row = ttk.Frame(st_frame); tc_row.pack(fill="x", padx=6, pady=2)
    ttk.Label(tc_row, text="直接印字 · 文字颜色：").pack(side="left")
    tc_var = tk.StringVar(value="white" if str(style.get("text_color", "")).strip().upper() in ("#FFFFFF", "#FFF") else "black")
    def set_text_theme(theme):
        if theme == "white":
            col_vars["text_color"].set("#FFFFFF")
            col_vars["sub_color"].set("#E8E8E8")
        else:
            col_vars["text_color"].set("#1A1A1A")
            col_vars["sub_color"].set("#555555")
    rb_black = ttk.Radiobutton(tc_row, text="黑色字", variable=tc_var, value="black",
                               command=lambda: set_text_theme("black"))
    rb_white = ttk.Radiobutton(tc_row, text="白色字", variable=tc_var, value="white",
                               command=lambda: set_text_theme("white"))
    rb_black.pack(side="left"); rb_white.pack(side="left", padx=8)
    ttk.Label(tc_row, text="（也可在上方手动改颜色）", foreground="#888").pack(side="left", padx=4)

    def update_style_controls():
        preset = choice_value(PRESET_CHOICES, preset_var.get())
        bs = choice_value(BORDER_CHOICES, bs_var.get())
        on_band = (preset == "classic" and bs == "solid") or bs == "polaroid"
        bm_combo.configure(state="readonly" if (preset == "classic" and bs == "solid") else "disabled")
        st = "disabled" if on_band else "normal"
        pos_combo.configure(state="disabled" if (on_band or preset == "classic") else "readonly")
        rb_black.configure(state=st); rb_white.configure(state=st)
    pr_combo.bind("<<ComboboxSelected>>", lambda _e: update_style_controls())
    bs_combo.bind("<<ComboboxSelected>>", lambda _e: update_style_controls())
    update_style_controls()

    r4 = ttk.Frame(st_frame); r4.pack(fill="x", padx=6, pady=4)
    ttk.Label(r4, text="输出后缀：").pack(side="left")
    suf_var = tk.StringVar(value=style.get("suffix", "_wm"))
    ttk.Entry(r4, textvariable=suf_var, width=10).pack(side="left")
    ttk.Label(r4, text="（成片=原名+后缀，原图不动）", foreground="#888").pack(side="left", padx=6)

    def collect():
        fm = next(v for lab, v in FONT_CHOICES if lab == fm_var.get())
        fs = next(v for lab, v in FONT_CHOICES if lab == fs_var.get())
        preset = choice_value(PRESET_CHOICES, preset_var.get())
        bs = choice_value(BORDER_CHOICES, bs_var.get())
        bm = choice_value(BM_CHOICES, bm_var.get()) if (preset == "classic" and bs == "solid") else "none"
        return {
            "signature_png": sig_var.get().strip(),
            "fields": {
                **{k: bool(v.get()) for k, v in fvars.items()},
                "location": loc_var.get().strip(),
            },
            "style": {
                "preset": preset,
                "border_style": bs,
                "position": choice_value(POS_CHOICES, pos_var.get()),
                "font_main": fm, "font_sub": fs,
                "border_ratio": round(float(br_var.get()), 4),
                "border_mode": bm,
                "bg_color": col_vars["bg_color"].get().strip() or "#FFFFFF",
                "text_color": col_vars["text_color"].get().strip() or "#1A1A1A",
                "sub_color": col_vars["sub_color"].get().strip() or "#888888",
                "font_size_ratio": round(float(fr_var.get()), 5),
                "suffix": suf_var.get().strip() or "_wm",
            },
        }

    # ---------- 预览 ----------
    def do_preview():
        photo = filedialog.askopenfilename(
            title="选择一张照片预览效果",
            filetypes=[("图片", "*.jpg *.jpeg *.png *.webp *.tif *.tiff"), ("所有文件", "*.*")],
        )
        if not photo:
            return
        try:
            canvas, _ = wm.render_image(photo, collect())
            pv = canvas.copy()
            pv.thumbnail((1000, 800), Image.LANCZOS)
            top = tk.Toplevel(root)
            top.title("预览效果（仅展示，不保存）")
            img = ImageTk.PhotoImage(pv)
            lbl = ttk.Label(top, image=img)
            lbl.image = img
            lbl.pack(padx=8, pady=8)
        except Exception as e:
            messagebox.showerror("预览失败", str(e))

    # ---------- 恢复默认 ----------
    def reset_defaults():
        sig_var.set("")
        for k, v in fvars.items():
            v.set(k != "lens")
        loc_var.set("")
        fm_var.set(font_label("medium"))
        fs_var.set(font_label("sans"))
        br_var.set(0.11); br_lbl.config(text="11.0%")
        fr_var.set(0.018); fr_lbl.config(text="1.80%")
        preset_var.set(choice_label(PRESET_CHOICES, "classic"))
        bs_var.set(choice_label(BORDER_CHOICES, "solid"))
        pos_var.set(choice_label(POS_CHOICES, "br"))
        bm_var.set(choice_label(BM_CHOICES, "extend"))
        tc_var.set("black")
        col_vars["bg_color"].set("#FFFFFF")
        col_vars["text_color"].set("#1A1A1A")
        col_vars["sub_color"].set("#888888")
        suf_var.set("_wm")
        update_style_controls()

    # ---------- 底部按钮 ----------
    btns = ttk.Frame(root)
    btns.pack(fill="x", padx=12, pady=(4, 12))
    ttk.Button(btns, text="选张照片预览效果", command=do_preview).pack(side="left")
    ttk.Button(btns, text="恢复默认", command=reset_defaults).pack(side="left", padx=8)

    def save():
        data = collect()
        # 保留 config.json 里其它字段（Configured / DestinationRoot / filter_log 等），
        # 并写 UTF-8 BOM，兼容 PowerShell 5.1 读取中文。
        try:
            with open(wm.CONFIG_PATH, "r", encoding="utf-8-sig") as f:
                old = json.load(f)
            if not isinstance(old, dict):
                old = {}
        except Exception:
            old = {}
        old.update(data)
        with open(wm.CONFIG_PATH, "w", encoding="utf-8-sig") as f:
            json.dump(old, f, ensure_ascii=False, indent=2)
        messagebox.showinfo("已保存", "设置已保存到 config.json。\n以后右键照片就会按新设置出图。")

    ttk.Button(btns, text="保存设置", command=save).pack(side="right")
    ttk.Button(btns, text="关闭", command=root.destroy).pack(side="right", padx=8)

    root.mainloop()
