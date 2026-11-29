# Discord-style Telegram themes

Telegram themes recreating Discord's **Retro Raincloud** (light) and **Dusk** (dark) gradient themes.

| File | Platform | Background |
|---|---|---|
| `Discord Retro Raincloud.attheme`, `Discord Dusk.attheme` | Android | native animated 4-colour gradient |
| `Discord Retro Raincloud.tgios-theme`, `Discord Dusk.tgios-theme` | iOS | native animated 4-colour gradient |
| `Discord Retro Raincloud.tdesktop-theme`, `Discord Dusk.tdesktop-theme` | Windows / macOS / Linux | the same gradient, rendered into the theme |

Install: send the file to Saved Messages, tap or click it, then apply.

The same gradient can also be set on its own with these links:

- Retro Raincloud: https://t.me/bg/b8cfdd~c3c8e0~a0c0d2~cad0e6
- Dusk: https://t.me/bg/35476d~333e62~2e2343~302c4e

Colours come from Discord's client CSS: gradient stops (`--bg-gradient-*`), gradient angle and stops
(`--custom-theme-background`), overlay opacities (`--bg-overlay-opacity-*`) and text tokens. The
wallpaper colours are Discord's gradient colours placed on Telegram's animated-gradient points so the
diagonal (Raincloud) or vertical (Dusk) direction matches Discord.

`generator/gen.py` rebuilds every file; it expects Telegram's `ThemeColors.java`, `night.attheme`,
lib_ui `colors.palette` and the desktop night theme in a `src/` folder next to it, plus
`ios_template.tgios-theme`.
