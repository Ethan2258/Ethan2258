"""Download the Telegram files the generator reads into ./src (pinned commits, so builds are reproducible).

    python fetch_sources.py            # pinned versions below
    python fetch_sources.py --latest   # current upstream branches, to pick up new theme keys

After --latest, rebuild, run check.py, and update the pins if the result is good.
"""
import io, os, sys, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'src')

# (repository, pinned commit, branch for --latest, path in repository, local name)
FILES = [
    ('DrKLO/Telegram', '378037ad3c81fe838d8e16fbf3af0b4b58e9f0df', 'master',
     'TMessagesProj/src/main/java/org/telegram/ui/ActionBar/ThemeColors.java', 'ThemeColors.java'),
    ('DrKLO/Telegram', '378037ad3c81fe838d8e16fbf3af0b4b58e9f0df', 'master',
     'TMessagesProj/src/main/assets/night.attheme', 'night.attheme'),
    ('desktop-app/lib_ui', 'ed2c3c7d055c8cd4f4f87d7a0e652aae3115dd14', 'master',
     'ui/colors.palette', 'colors.palette'),
    ('telegramdesktop/tdesktop', '763d966fadc94d49dca1f847190595669f4dadff', 'dev',
     'Telegram/Resources/night.tdesktop-theme', 'night.tdesktop-theme'),
]


def main():
    latest = '--latest' in sys.argv
    os.makedirs(SRC, exist_ok=True)
    for repo, commit, branch, path, local in FILES:
        ref = branch if latest else commit
        url = f'https://raw.githubusercontent.com/{repo}/{ref}/{path}'
        print(f'{local:24} <- {repo}@{ref[:12]}')
        with urllib.request.urlopen(url, timeout=60) as r:
            data = r.read()
        with open(os.path.join(SRC, local), 'wb') as f:
            f.write(data)
        if local.endswith('.tdesktop-theme'):
            # the desktop Night theme is a zip; the generator reads its colors.tdesktop-theme
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                os.makedirs(os.path.join(SRC, 'nightdt'), exist_ok=True)
                with open(os.path.join(SRC, 'nightdt', 'colors.tdesktop-theme'), 'wb') as f:
                    f.write(z.read('colors.tdesktop-theme'))


if __name__ == '__main__':
    main()
