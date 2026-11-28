# Discord-style Telegram themes

Telegram themes recreating Discord's **Retro Raincloud** (light) and **Dusk** (dark) gradient themes.

| File | Platform |
|---|---|
| `Discord Retro Raincloud.attheme`, `Discord Dusk.attheme` | Android |
| `Discord Retro Raincloud.tdesktop-theme`, `Discord Dusk.tdesktop-theme` | Windows / macOS / Linux desktop |

The chat background uses Telegram's native animated 4-colour gradient (Android). On desktop and iOS,
open these links in Telegram to set the same gradient background:

- Retro Raincloud: https://t.me/bg/cccce3~9cbdd0~d9d8ea~bad1de
- Dusk: https://t.me/bg/29202a~3a4154~1f1820~2c313f

Colours come from Discord's client CSS: gradient stops (`--bg-gradient-*`), gradient angle and stops
(`--custom-theme-background`), overlay opacities (`--bg-overlay-opacity-*`) and text tokens.
`generator/gen.py` rebuilds the files; it expects Telegram's `ThemeColors.java`, `night.attheme`,
lib_ui `colors.palette` and the desktop night theme in a `src/` folder next to it.
