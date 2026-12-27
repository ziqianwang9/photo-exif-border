# 照片 EXIF 信息边框（Windows）

> **v1.7**（2026-12-27）：新增**七种边框样式**（纯色 / 四周细线 / 双细线 / 胶片齿孔 / 拍立得宽底边 / 四角取景框 / 无边框），与六种水印文字排布**自由组合**，颜色由「背景色」统一控制。保留 v1.6 的六种水印样式与位置选择、v1.5 的无白边黑/白字直接印字、v1.4 的**滤镜名**字段（自动读 `filter_log.csv` / `_滤镜日志.csv`，按文件名匹配，无记录自动隐藏）。免装 Python、右键即用、只处理你选中的照片、不上传网络。

选中照片 → 右键 → **「照片加信息边框」**，按设置加底部白边，或直接把签名和拍摄信息印在照片上。原图不动，成片在原目录、文件名加 `_wm` 后缀。

效果（底部白边三段式：左签名 / 中参数 / 右日期地点）：

![效果预览](sample/效果预览.png)

---

## 怎么更新（老用户）

双击 **`检查更新.bat`** 才会联网查最新版本（平时使用完全不联网）；有新版时按提示确认即可自动覆盖程序文件。
`config.json`、台账、日志、签名、素材等个人文件**一律不碰**，右键菜单与开机自启也不用重装。
若网络不通，手动下载新版 ZIP 解压到原文件夹覆盖即可，效果相同。
## 一、安装
1. 下载本仓库（Code → Download ZIP），解压到任意目录，例如 `D:\照片信息边框`。
   - **解压后不要删除或移动这个文件夹**，右键菜单依赖它的位置。
2. 双击 **`① 一键安装.bat`**，看到「安装完成」即可，无需管理员权限。
3. 双击 **`打开设置.bat`** 打开图形设置窗口：选签名 PNG、勾选要显示的字段、填自定义地点、调字体/白边/字号/颜色，可「选张照片预览效果」，满意后点「保存设置」。

## 二、使用
- **右键**：选中一张或多张照片 → 右键 →「照片加信息边框」（Win11 若首层没有，点「显示更多选项」）。
- **拖拽**：把照片拖到 `③ 批量加水印(拖进来).bat` 上。
- **文件夹**：把照片放进 `待处理照片` 文件夹，直接双击 `照片加水印.exe`。

成片在原照片旁边，如 `DSC02254.JPG` → `DSC02254_wm.JPG`，**保留原图 EXIF**。

## 三、配置项

推荐用 **`打开设置.bat`** 的图形界面改（所见即所得，可预览）；也可以手动编辑 `config.json`：

```json
{
  "signature_png": "signature/sign.png",
  "filter_log": "",
  "fields": {
    "camera": true, "lens": false, "focal": true, "aperture": true,
    "shutter": true, "iso": true, "date": true, "filter": true, "location": "杭州 · 西湖"
  },
  "style": {
    "preset": "classic", "border_style": "solid", "position": "br",
    "font_main": "medium", "font_sub": "sans",
    "border_ratio": 0.11, "border_mode": "extend",
    "bg_color": "#FFFFFF",
    "text_color": "#1A1A1A", "sub_color": "#888888",
    "font_size_ratio": 0.018, "suffix": "_wm"
  }
}
```
- `signature_png`：透明底签名 PNG 路径，放 `signature/` 文件夹；留空 `""` 则不显示。
- `fields`：每项 true/false 开关；`location` 填自定义地点文字，留空则不显示。
- **滤镜名（`fields.filter`）**：读取 Nolan ZVE10-Plugin 的滤镜记录（SD 卡 `ZVP/filter_log.csv`，或相机备份工具合并到备份根目录的 `_滤镜日志.csv`），按文件名匹配 `look_name` 滤镜名，显示在副行（与镜头名并列）；原厂 STOCK（无滤镜）或查不到记录时自动隐藏。
  - 自动查找顺序：`filter_log` 配置路径（可留空）→ 照片同目录 `filter_log.csv` / `_滤镜日志.csv` / `ZVP/filter_log.csv` → 逐级上级目录（最多 4 层，可命中备份根目录 `_滤镜日志.csv`）→ 工具目录。也可在 `config.json` 用 `"filter_log": "D:/.../filter_log.csv"` 手动指定。
- **智能缺项降级**：照片没有某项 EXIF（或对应字段关掉）时自动隐藏，不留空档和多余分隔符。
- `style.preset`：水印样式，六种可选：

| 值 | 样式 | 输出尺寸 | 说明 |
|---|---|---|---|
| `classic` | 底部白边三段式 | 由 `border_mode` 决定 | 签名 / 参数 / 日期三栏，信息最全 |
| `corner` | 右下角叠印 | 与原图一致 | 直接印在画面上，黑/白字可选 |
| `minimal` | 极简细线角标 | 与原图一致 | 细线 + 小签名 + 一行参数，最克制 |
| `film` | 胶片边框 | 四周略加宽 | 白边 + 齿孔 + 左下参数 + 右上帧号 |
| `seal` | 竖排印章 + 参数 | 与原图一致 | 朱红「日常」方印 + 参数 |
| `single` | 单行纯参数 | 与原图一致 | 只有一行参数，无签名无边框 |

- `style.border_style`：边框样式，与水印样式自由组合，颜色统一取 `bg_color`（默认白，可改黑或任意色）：

| 值 | 边框 | 输出尺寸 |
|---|---|---|
| `solid` | 纯色边框（经典样式下为底部三段式白边） | 由 `border_mode` 决定 |
| `thin` | 四周细线框 | 与原图一致 |
| `double` | 双细线框 | 与原图一致 |
| `film` | 胶片齿孔边框 | 四周略加宽 |
| `polaroid` | 拍立得宽底边（签名+参数落在底边） | 底部加宽 |
| `corner` | 四角取景框线 | 与原图一致 |
| `none` | 无边框 | 与原图一致 |

- 未写 `border_style` 时按 `preset` 自动兼容旧配置（`film` → `film` 边框，其余 → `solid`）。
- `style.position`：直接印类的位置，`br`（右下，默认）/ `bl`（左下）/ `tr`（右上）/ `tl`（左上）；`preset=film` 且 `border_style=film` 时固定左下参数、右上帧号。
- `style.font_main` / `font_sub`：可选 `sans`（黑体常规）/ `medium`（黑体中等）/ `bold`（黑体粗）/ `serif`（宋体）。
- `border_ratio`：白边高度占图片宽度的比例；`font_size_ratio`：字号比例；`suffix`：输出后缀。
- `border_mode`：仅 `classic` 生效。`extend` = 向下扩展画布，整图变高；`overlay` = 白边覆盖照片底部，**输出分辨率/比例与原图一致**。未写 `preset` 时按 `border_mode` 自动兼容旧配置（`none` → `corner`，其余 → `classic`）。

## 四、卸载（只删本工具，不碰照片）
双击 **`② 一键卸载.bat`**，输入 `Y`。只移除右键菜单和删除本工具文件夹，**不会动你的任何照片**。想再用重新解压安装即可。

## 五、常见问题
**Q：参数没显示全？**
A：照片本身要有 EXIF。微信 / 抖音 / 社交平台转存过的图通常被抹掉 EXIF，只剩签名或空白；用相机原片才有完整参数。

**Q：签名怎么放？**
A：透明底 PNG 放进 `signature/`，config.json 的 `signature_png` 填 `signature/你的文件名.png`。

**Q：想换字体 / 白边颜色 / 字号？**
A：双击 `打开设置.bat`，在图形界面里调好点「保存设置」即可，下次处理生效；也可手动改 `config.json` 的 `style` 段。

## 六、许可与来源
- 本工具的封装脚本与右键菜单部分：MIT 许可，可自由使用、修改、分发。
- 核心依赖 **Pillow**（HPND 许可）；打包用 **PyInstaller**（GPLv3 + bootloader 例外，不传染打包产物）。
- 附带字体 **思源黑体 / 思源宋体（Noto Sans / Serif CJK）**：**SIL OFL 1.1**，允许商用与随软件再分发，详见 `fonts/字体许可说明.txt`。
- 不含任何相机品牌 Logo、不采集或上传任何数据，全部本地处理。
