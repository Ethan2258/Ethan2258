"""Bundle the six theme files into one download: a folder per platform, an install guide and the previews.

    python package.py [theme_dir] [zip_path]

Defaults: the theme folder above this one, and Discord-Telegram-Themes.zip inside it. Entries use a fixed
timestamp, so the same themes always give a byte-identical zip.
"""
import os, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(HERE)
ZIP = sys.argv[2] if len(sys.argv) > 2 else os.path.join(DIR, 'Discord-Telegram-Themes.zip')
ROOT = 'Discord Telegram Themes'
STAMP = (2024, 1, 1, 0, 0, 0)

LAYOUT = [
    ('Android', 'attheme'),
    ('iOS', 'tgios-theme'),
    ('Desktop', 'tdesktop-theme'),
]
THEMES = ['Retro Raincloud', 'Dusk']
PREVIEWS = ['preview Retro Raincloud.png', 'preview Dusk.png']

GUIDE = """Discord 风格 Telegram 主题
================================

两款主题：复古雨云 Retro Raincloud（浅色）、黄昏 Dusk（深色）。
Telegram 每个客户端的主题格式不同，按设备选对应文件夹里的文件：

  Android/   安卓手机、平板          .attheme
  iOS/       iPhone、iPad            .tgios-theme
  Desktop/   Windows、macOS、Linux   .tdesktop-theme

安装
  1. 把文件发到 Telegram 的「收藏夹」（Saved Messages）。
  2. 在这台设备上点开文件，再点「应用」。
  也可以把六个文件全发到收藏夹，每台设备点各自格式的那个。

只想换聊天背景（四色动态渐变）
  复古雨云: https://t.me/bg/bfcdd7~c9cadc~aec0cc~cfd2e1
  黄昏:     https://t.me/bg/323c53~31374c~2d2839~2e2d40

预览图在 Previews/ 里（按主题颜色绘制的示意图，不是真机截图）。
非官方作品，与 Discord、Telegram 无关。


Discord-style Telegram themes
=============================

Retro Raincloud (light) and Dusk (dark). Each Telegram app has its own theme format:

  Android/   Android phones and tablets   .attheme
  iOS/       iPhone and iPad              .tgios-theme
  Desktop/   Windows, macOS, Linux        .tdesktop-theme

Install: send the file to Saved Messages, open it on that device, then tap Apply.
Background only: use the two t.me/bg links above. Previews/ has mock-ups, not screenshots. Unofficial.
"""


def add(z, arc, data):
    info = zipfile.ZipInfo(f'{ROOT}/{arc}', date_time=STAMP)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    z.writestr(info, data)


def main():
    with zipfile.ZipFile(ZIP, 'w') as z:
        add(z, 'README.txt', GUIDE.replace('\n', '\r\n').encode('utf-8'))
        for folder, ext in LAYOUT:
            for t in THEMES:
                name = f'Discord {t}.{ext}'
                with open(os.path.join(DIR, name), 'rb') as f:
                    add(z, f'{folder}/{name}', f.read())
        for p in PREVIEWS:
            path = os.path.join(DIR, 'previews', p)
            if os.path.exists(path):
                with open(path, 'rb') as f:
                    add(z, f'Previews/{p}', f.read())
    print(f'packaged {ZIP}')


if __name__ == '__main__':
    main()
