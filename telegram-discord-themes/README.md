# Discord 风格 Telegram 主题 · Discord-style Telegram themes

把 Discord 的两款渐变主题搬到 Telegram：**复古雨云 Retro Raincloud**（浅色）和 **黄昏 Dusk**（深色）。
Android、iOS、桌面端各一份，聊天背景是 Telegram 原生的四色动态渐变。非官方作品，与 Discord、Telegram 无关。

Two of Discord's gradient themes, **Retro Raincloud** (light) and **Dusk** (dark), for Telegram on Android,
iOS and desktop, with Telegram's native animated 4-colour chat background. Unofficial.

| 复古雨云 Retro Raincloud | 黄昏 Dusk |
|---|---|
| ![Retro Raincloud](previews/preview%20Retro%20Raincloud.png) | ![Dusk](previews/preview%20Dusk.png) |
| ![Retro Raincloud desktop](previews/preview%20Retro%20Raincloud%20desktop.png) | ![Dusk desktop](previews/preview%20Dusk%20desktop.png) |

预览图是按主题颜色绘制的示意图，不是真机截图。The previews are mock-ups drawn from the theme colours, not screenshots.

## 安装 · Install

**一次下载全部 · Everything in one download:** [`Discord-Telegram-Themes.zip`](Discord-Telegram-Themes.zip)
（按 Android / iOS / Desktop 分好文件夹，附安装说明和预览图 · one folder per platform, with an install guide and previews）

| 平台 Platform | 复古雨云 | 黄昏 |
|---|---|---|
| Android | `Discord Retro Raincloud.attheme` | `Discord Dusk.attheme` |
| iOS | `Discord Retro Raincloud.tgios-theme` | `Discord Dusk.tgios-theme` |
| Windows / macOS / Linux | `Discord Retro Raincloud.tdesktop-theme` | `Discord Dusk.tdesktop-theme` |

1. 把文件发到「收藏夹 / Saved Messages」。Send the file to Saved Messages.
2. 点开文件，再点「应用 / Apply」。Tap or click it, then Apply.

只想要聊天背景的话，可以直接打开这两个链接 · Background only:

- 复古雨云 Retro Raincloud: https://t.me/bg/bfcdd7~c9cadc~aec0cc~cfd2e1
- 黄昏 Dusk: https://t.me/bg/323c53~31374c~2d2839~2e2d40

## 配色 · Palette

![Palette](previews/swatch.png)

| | 复古雨云 Retro Raincloud | 黄昏 Dusk |
|---|---|---|
| 强调色 Accent | `#606aa9` | `#7c82b8` |
| 聊天背景 Chat background | `#bfcdd7` `#c9cadc` `#aec0cc` `#cfd2e1` | `#323c53` `#31374c` `#2d2839` `#2e2d40` |
| 我的消息 Outgoing bubbles | `#e0e4f7` → `#d2d9f0`, dark text | `#4a5079` → `#3e446a`, white text |

- 渐变的色标、角度、遮罩不透明度和文字颜色取自 Discord 客户端 CSS（`--bg-gradient-*`、`--custom-theme-background`、`--bg-overlay-*`、文字 token）。
  Gradient stops, angle, overlay opacities and text colours come from Discord's client CSS.
- 界面颜色都收敛到一套小的设计 token（带色调的中性色阶、强调色阶、红绿橙三组状态色），每个主题约 40 种；头像、图表等身份色另算。
  UI colours snap to a small token set per theme, about 40 distinct colours (identity colours such as avatars and charts aside).
- 图片查看器、语音聊天、通话这些 Telegram 永远画成深色的界面，也换成了主题自己的深色和强调色。
  The screens Telegram always draws dark (media viewer, voice chats, calls) use each theme's dark surfaces too.

More detail: [chat details](previews/details.png), [always-dark screens](previews/darkui.png),
[bubbles](previews/bubbles_light.png) / [dark](previews/bubbles_dark.png), [badges and rings](previews/circles.png).

## 校验 · Validation

`generator/check.py` 每次构建都会检查 · runs on every build:

- 键名：每个键都在 Telegram 当前的键表里（Android `ThemeColors.java`、桌面 `colors.palette`），没有键落回 Telegram 默认的蓝色；
  iOS 文件的结构和 Telegram-iOS 的 `PresentationThemeCodable` 解码器逐项对过。
  Keys match Telegram's current key lists; none is left on a stock default. The iOS files were checked against
  Telegram-iOS's theme decoder.
- 对比度：正文 ≥ 4.5:1，次要文字和图标 ≥ 3:1；照片上的时间、进度圈保持白色。
  Contrast: body text ≥ 4.5:1, secondary text and icons ≥ 3:1; text over photos stays white.
- 没有残留的 Telegram 天蓝、绿色（统计图表除外）。No stock Telegram sky blue or green left (charts excepted).

还没有在真机上逐屏核对过。Not yet checked screen by screen on real devices.

## 重新生成 · Rebuild

需要 Python 3、`numpy`、`Pillow`；预览图还需要文泉驿正黑、DejaVu Sans 和 Noto Color Emoji 字体。
Needs Python 3 with `numpy` and `Pillow`; the previews also use the WenQuanYi Zen Hei, DejaVu Sans and Noto Color Emoji fonts.

```sh
cd generator
./build.sh          # 下载固定版本的 Telegram 源文件 → 生成 → 校验 → 预览 → 复制到本目录 → 打包
                    # fetch pinned Telegram sources → generate → check → previews → install here → zip
```

| 文件 File | 作用 Purpose |
|---|---|
| `gen.py` | 主题规格和三个平台的生成器 · theme specs and the three platform builders |
| `ramps.py` | 设计 token 和颜色吸附 · design tokens and snapping |
| `fixers.py`, `autopair.py` | 前景/背景配对和对比度修复 · foreground/background pairing and contrast repair |
| `check.py` | 校验 · validation |
| `package.py` | 打包成 `Discord-Telegram-Themes.zip` · builds the download zip |
| `fetch_sources.py` | 下载固定版本的 Telegram 文件（`--latest` 取最新）· pinned Telegram sources (`--latest` for upstream) |
| `ios_template.tgios-theme` | iOS 主题模板 · iOS theme template |
| `preview.py`, `details.py`, `darkui.py`, `swatch.py`, `bubbles.py`, `circles.py` | 预览图 · preview images |
