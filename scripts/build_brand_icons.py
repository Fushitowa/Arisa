"""Generate Arisa's desktop and web icons from the supplied logo."""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BRANDING = ROOT / 'assets' / 'branding'
SOURCE = BRANDING / 'arisa-app-logo-source.png'


def main():
    with Image.open(SOURCE) as source:
        if source.width != source.height:
            raise ValueError('The application logo must be square.')
        logo = source.convert('RGBA')
        icon = logo.resize((512, 512), Image.Resampling.LANCZOS)
        icon.save(BRANDING / 'arisa-app-icon.png')
        icon.save(ROOT / 'public' / 'arisa-icon.png')
        logo.save(BRANDING / 'arisa-app-icon.ico', sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])


if __name__ == '__main__':
    main()
