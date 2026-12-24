# 照片 EXIF 信息边框（Windows）

> **v1.1**（2026-12-24）：修复竖拍照片（EXIF Orientation）加水印后方向被二次旋转、竖图变横图的问题。给照片一键加底部白边 + 签名 PNG + 相机参数 / 日期 / 自定义地点。免装 Python、右键即用、只处理你选中的照片、不上传网络。

选中照片 → 右键 → **「照片加信息边框」**，即在照片下方拼一条白边，把你的签名和拍摄信息排上去。原图不动，成片在原目录、文件名加 `_wm` 后缀。

效果（底部白边三段式：左签名 / 中参数 / 右日期地点）：

![效果预览](sample/效果预览.png)

---

## 一、安装
1. 下载本仓库（Code → Download ZIP），解压到任意目录，例如 `D:\照片信息边框`。
   - **解压后不要删除或移动这个文件夹**，右键菜单依赖它的位置。
2. 双击 **`① 一键安装.bat`**，看到「安装完成」即可，无需管理员权限。
3. 双击 **`打开设置.bat`**，用记事本改 `config.json`：放好签名 PNG、选要显示的字段、填自定义地点，保存。

## 二、使用
- **右键**：选中一张或多张照片 → 右键 →「照片加信息边框」（Win11 若首层没有，点「显示更多选项」）。
- **拖拽**：把照片拖到 `③ 批量加水印(拖进来).bat` 上。
- **文件夹**：把照片放进 `待处理照片` 文件夹，直接双击 `照片加水印.exe`。

成片在原照片旁边，如 `DSC02254.JPG` → `DSC02254_wm.JPG`，**保留原图 EXIF**。

## 三、配置项（config.json）
```json
{
  "signature_png": "signature/sign.png",
  "fields": {
    "camera": true, "lens": false, "focal": true, "aperture": true,
    "shutter": true, "iso": true, "date": true, "location": "杭州 · 西湖"
  },
  "style": {
    "font_main": "medium", "font_sub": "sans",
    "border_ratio": 0.11, "bg_color": "#FFFFFF",
    "text_color": "#1A1A1A", "sub_color": "#888888",
    "font_size_ratio": 0.018, "suffix": "_wm"
  }
}
```
- `signature_png`：透明底签名 PNG 路径，放 `signature/` 文件夹；留空 `""` 则不显示。
- `fields`：每项 true/false 开关；`location` 填自定义地点文字，留空则不显示。
- **智能缺项降级**：照片没有某项 EXIF（或对应字段关掉）时自动隐藏，不留空档和多余分隔符。
- `style.font_main` / `font_sub`：可选 `sans`（黑体常规）/ `medium`（黑体中等）/ `bold`（黑体粗）/ `serif`（宋体）。
- `border_ratio`：白边高度占图片宽度的比例；`font_size_ratio`：字号比例；`suffix`：输出后缀。

## 四、卸载（只删本工具，不碰照片）
双击 **`② 一键卸载.bat`**，输入 `Y`。只移除右键菜单和删除本工具文件夹，**不会动你的任何照片**。想再用重新解压安装即可。

## 五、常见问题
**Q：参数没显示全？**
A：照片本身要有 EXIF。微信 / 抖音 / 社交平台转存过的图通常被抹掉 EXIF，只剩签名或空白；用相机原片才有完整参数。

**Q：签名怎么放？**
A：透明底 PNG 放进 `signature/`，config.json 的 `signature_png` 填 `signature/你的文件名.png`。

**Q：想换字体 / 白边颜色 / 字号？**
A：双击 `打开设置.bat` 改 `config.json` 的 `style` 段，保存后下次处理即生效。

## 六、许可与来源
- 本工具的封装脚本与右键菜单部分：MIT 许可，可自由使用、修改、分发。
- 核心依赖 **Pillow**（HPND 许可）；打包用 **PyInstaller**（GPLv3 + bootloader 例外，不传染打包产物）。
- 附带字体 **思源黑体 / 思源宋体（Noto Sans / Serif CJK）**：**SIL OFL 1.1**，允许商用与随软件再分发，详见 `fonts/字体许可说明.txt`。
- 不含任何相机品牌 Logo、不采集或上传任何数据，全部本地处理。
