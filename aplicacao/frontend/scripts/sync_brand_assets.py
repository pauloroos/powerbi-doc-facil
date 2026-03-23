import io
import shutil
import struct
from pathlib import Path

from PIL import Image, ImageDraw


def _build_multi_size_ico(source_png: Path, target_ico: Path) -> None:
    """Gera ICO com 7 tamanhos reais (Pillow sozinho gera só 1 frame)."""
    src = Image.open(source_png).convert("RGBA")
    sizes = [256, 128, 64, 48, 32, 24, 16]

    png_blobs: list[tuple[int, int, bytes]] = []
    for s in sizes:
        resized = src.resize((s, s), Image.LANCZOS)
        buf = io.BytesIO()
        resized.save(buf, format="PNG")
        w = 0 if s == 256 else s
        h = 0 if s == 256 else s
        png_blobs.append((w, h, buf.getvalue()))

    num = len(png_blobs)
    header = struct.pack("<HHH", 0, 1, num)
    offset = 6 + num * 16
    dir_entries = b""
    img_data = b""
    for w, h, data in png_blobs:
        dir_entries += struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(data), offset)
        img_data += data
        offset += len(data)

    target_ico.parent.mkdir(parents=True, exist_ok=True)
    with open(target_ico, "wb") as f:
        f.write(header + dir_entries + img_data)


def main() -> None:
    frontend_root = Path(__file__).resolve().parents[1]
    app_root = frontend_root.parent
    public_dir = frontend_root / "public"
    build_dir = frontend_root / "build"

    source_ico = app_root / "favicon.ico"
    source_png = app_root / "icone.png"

    if not source_ico.is_file():
        if not source_png.is_file():
            raise FileNotFoundError(
                f"Icone nao encontrado. Coloque aplicacao/favicon.ico ou aplicacao/icone.png"
            )
        _build_multi_size_ico(source_png, source_ico)
        print(f"  favicon.ico gerado a partir de icone.png")

    public_dir.mkdir(parents=True, exist_ok=True)
    build_dir.mkdir(parents=True, exist_ok=True)

    shutil.copy2(source_ico, build_dir / "icon.ico")
    print(f"  build/icon.ico OK")

    shutil.copy2(source_ico, public_dir / "favicon.ico")
    print(f"  public/favicon.ico OK")

    if source_png.is_file():
        shutil.copy2(source_png, public_dir / "favicon.png")
        print(f"  public/favicon.png OK")

    assets_dir = app_root / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_ico, assets_dir / "icon.ico")
    print(f"  assets/icon.ico OK")

    if source_png.is_file():
        shutil.copy2(source_png, assets_dir / "report-default-logo.png")
        print(f"  assets/report-default-logo.png OK")

    for i in range(1, 5):
        path = public_dir / f"pbi-ajuda-0{i}.png"
        if path.is_file():
            continue
        img = Image.new("RGB", (880, 520), color=(245, 247, 250))
        draw = ImageDraw.Draw(img)
        draw.rectangle((16, 16, 864, 504), outline=(180, 190, 200), width=2)
        draw.text((48, 220), f"Captura do passo {i}", fill=(40, 50, 70))
        draw.text((48, 270), f"Substitua por: public/{path.name}", fill=(90, 100, 120))
        img.save(path, format="PNG")
        print(f"  placeholder {path.name} criado")


if __name__ == "__main__":
    main()
