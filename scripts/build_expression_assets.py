"""Extract the supplied Arisa expression sheet into runtime portraits."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'assets' / 'expressions' / 'arisa-expression-sheet.png'
OUTPUT = ROOT / 'public' / 'characters' / 'arisa' / 'expressions'
NAMES = (
    ('happy', 'sad', 'angry', 'surprised', 'excited'),
    ('flustered', 'confused', 'thinking', 'tired', 'shy'),
    ('pouting', 'ai-mode', 'worried', 'doubtful', 'love'),
)
# Bounds exclude the sheet's frames and printed labels.
X_EDGES = (0, 324, 622, 925, 1236, 1536)
Y_BOUNDS = ((9, 314), (361, 634), (690, 972))


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with Image.open(SOURCE) as sheet:
        if sheet.size != (1536, 1024):
            raise ValueError('Expected the original 1536 × 1024 expression sheet.')
        for row, names in enumerate(NAMES):
            top, bottom = Y_BOUNDS[row]
            for col, name in enumerate(names):
                left, right = X_EDGES[col] + 10, X_EDGES[col + 1] - 10
                portrait = sheet.crop((left, top, right, bottom)).convert('RGBA')
                # Soften only the outer edge of the dark backdrop for the app panel.
                mask = Image.new('L', portrait.size, 0)
                ImageDraw.Draw(mask).rounded_rectangle(
                    (7, 5, portrait.width - 8, portrait.height - 9), radius=22, fill=255
                )
                portrait.putalpha(mask.filter(ImageFilter.GaussianBlur(5)))
                scale = 320 / max(portrait.size)
                portrait = portrait.resize(
                    (round(portrait.width * scale), round(portrait.height * scale)),
                    Image.Resampling.LANCZOS,
                )
                canvas = Image.new('RGBA', (320, 320))
                canvas.alpha_composite(portrait, ((320 - portrait.width) // 2, 320 - portrait.height))
                canvas.save(OUTPUT / f'{name}.png', optimize=True)


if __name__ == '__main__':
    main()
