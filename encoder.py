import base64
import hashlib
import json
from pathlib import Path

import qrcode
import qrcode.constants
from PIL import Image, ImageDraw, ImageFont

DEFAULT_CHUNK_SIZE = 1000  # bytes per chunk — safe for ECC level M, mobile-friendly density
DEFAULT_BOX_SIZE = 10
DEFAULT_BORDER = 4


def _add_label(img: Image.Image, text: str) -> Image.Image:
    w, h = img.size
    label_h = max(32, h // 10)
    canvas = Image.new("RGB", (w, h + label_h), "white")
    canvas.paste(img.convert("RGB"), (0, 0))
    draw = ImageDraw.Draw(canvas)
    font = None
    for font_name in ("arial.ttf", "Arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"):
        try:
            font = ImageFont.truetype(font_name, size=label_h - 8)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), text, font=font)
    tx = (w - (bbox[2] - bbox[0])) // 2
    ty = h + (label_h - (bbox[3] - bbox[1])) // 2
    draw.text((tx, ty), text, fill="black", font=font)
    return canvas


def encode_zip_to_qr(
    zip_path: str,
    output_dir: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    ecc=None,
    box_size: int = DEFAULT_BOX_SIZE,
    border: int = DEFAULT_BORDER,
    add_label: bool = True,
) -> list:
    """Split a file into chunks and save each chunk as a QR code PNG.

    Returns the list of output file paths.
    """
    if ecc is None:
        ecc = qrcode.constants.ERROR_CORRECT_M

    zip_path = Path(zip_path)
    if not zip_path.exists():
        raise FileNotFoundError(f"Input file not found: {zip_path}")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    data = zip_path.read_bytes()
    file_id = hashlib.md5(data).hexdigest()[:8]
    chunks = [data[i: i + chunk_size] for i in range(0, len(data), chunk_size)]
    total = len(chunks)

    print(f"File:       {zip_path.name} ({len(data):,} bytes)")
    print(f"Chunk size: {chunk_size} bytes  ->  {total} QR code(s)")
    print(f"File ID:    {file_id}")
    print(f"Output:     {output_dir}")
    print()

    if total > 100:
        print(f"Warning: {total} QR codes is a lot to scan. Consider a larger --chunk-size.")
        print()

    output_files = []
    for i, chunk in enumerate(chunks):
        payload = json.dumps(
            {"i": i, "n": total, "id": file_id, "d": base64.b64encode(chunk).decode()},
            separators=(",", ":"),
        )

        qr = qrcode.QRCode(error_correction=ecc, box_size=box_size, border=border)
        qr.add_data(payload)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")

        if add_label:
            img = _add_label(img, f"{i + 1} / {total}   [id: {file_id}]")
        else:
            img = img.convert("RGB")

        out_path = output_dir / f"qr_{i + 1:04d}_of_{total:04d}.png"
        img.save(str(out_path))
        output_files.append(str(out_path))
        print(f"\r  [{i + 1}/{total}] Saved {out_path.name}", end="", flush=True)

    print(f"\n\nDone. Scan all {total} QR code(s) with your phone.")
    return output_files
