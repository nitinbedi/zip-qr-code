import base64
import json
from pathlib import Path

from PIL import Image


def _decode_qr_pyzbar(img: Image.Image) -> list:
    from pyzbar.pyzbar import decode
    return [r.data.decode("utf-8") for r in decode(img)]


def _decode_qr_cv2(img: Image.Image) -> list:
    import cv2
    import numpy as np
    arr = cv2.cvtColor(np.array(img.convert("RGB")), cv2.COLOR_RGB2BGR)
    detector = cv2.QRCodeDetectorAruco() if hasattr(cv2, "QRCodeDetectorAruco") else cv2.QRCodeDetector()
    data, _, _ = detector.detectAndDecode(arr)
    return [data] if data else []


def _read_qr_strings(img: Image.Image) -> list:
    """Try pyzbar then cv2; return list of decoded UTF-8 strings."""
    try:
        results = _decode_qr_pyzbar(img)
        if results:
            return results
    except Exception:
        pass
    try:
        return _decode_qr_cv2(img)
    except Exception:
        return []


def decode_qr_image(image_path: str) -> dict | None:
    """Open an image, find a QR code, parse the JSON payload. Returns None on failure."""
    try:
        img = Image.open(image_path)
    except Exception as e:
        print(f"  [ERROR] Cannot open {Path(image_path).name}: {e}")
        return None

    for raw in _read_qr_strings(img):
        try:
            payload = json.loads(raw)
            if all(k in payload for k in ("i", "n", "id", "d")):
                return payload
        except (json.JSONDecodeError, KeyError):
            continue
    return None


def collect_images(image_args: list, dir_path: str | None) -> list:
    """Merge image paths from CLI args and/or a directory."""
    images = list(image_args)
    if dir_path:
        d = Path(dir_path)
        for ext in ("*.png", "*.jpg", "*.jpeg", "*.bmp", "*.webp", "*.PNG", "*.JPG", "*.JPEG"):
            images.extend(sorted(str(p) for p in d.glob(ext)))
    # Deduplicate while preserving order
    seen = set()
    result = []
    for p in images:
        if p not in seen:
            seen.add(p)
            result.append(p)
    return result


def decode_qr_to_zip(image_paths: list, output_path: str) -> bool:
    """Decode a set of QR code images and write the reassembled binary to output_path."""
    chunks: dict = {}
    total = None
    file_id = None

    print(f"Scanning {len(image_paths)} image(s)...\n")

    for path in image_paths:
        payload = decode_qr_image(path)
        name = Path(path).name

        if payload is None:
            print(f"  [FAIL] {name}  — no valid QR code found")
            continue

        idx = payload["i"]
        n = payload["n"]
        fid = payload["id"]

        if file_id is None:
            file_id = fid
            total = n
            print(f"  File ID: {file_id}   Total chunks: {total}\n")
        elif fid != file_id:
            print(f"  [SKIP] {name}  — belongs to a different file (id={fid})")
            continue

        if idx in chunks:
            print(f"  [DUP]  Chunk {idx + 1}/{total} already captured, skipping {name}")
            continue

        chunks[idx] = base64.b64decode(payload["d"])
        print(f"  [OK]   Chunk {idx + 1}/{total}:  {name}")

    if total is None:
        print("\nError: No valid QR codes found in the provided images.")
        return False

    missing = [i + 1 for i in range(total) if i not in chunks]
    if missing:
        print(f"\nError: Missing chunk(s): {missing}")
        print("Scan the corresponding QR code(s) and include those images, then try again.")
        return False

    data = b"".join(chunks[i] for i in range(total))
    out = Path(output_path)
    out.write_bytes(data)

    print(f"\nSuccess!  {out.name}  ({len(data):,} bytes)")
    return True
