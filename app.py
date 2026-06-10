#!/usr/bin/env python3
"""zip-qr-code: encode a ZIP file as QR codes, decode them back to a ZIP."""

import argparse
import sys

import qrcode.constants

ECC_MAP = {
    "L": qrcode.constants.ERROR_CORRECT_L,
    "M": qrcode.constants.ERROR_CORRECT_M,
    "Q": qrcode.constants.ERROR_CORRECT_Q,
    "H": qrcode.constants.ERROR_CORRECT_H,
}

EPILOG = """
Examples:
  # Encode archive.zip into QR images inside ./qrcodes/
  python app.py encode archive.zip

  # Encode with a custom chunk size and higher error correction
  python app.py encode archive.zip --output-dir ./out --chunk-size 800 --ecc Q

  # Decode: point at a directory of QR images
  python app.py decode --dir ./qrcodes --output restored.zip

  # Decode: pass individual image files
  python app.py decode qr_0001.png qr_0002.png qr_0003.png --output restored.zip

Error correction levels:
  L  ~7%  recovery   (smallest QR, densest)
  M  ~15% recovery   (default, good for phone cameras)
  Q  ~25% recovery   (better for worn/printed QR codes)
  H  ~30% recovery   (largest QR, most robust)
"""


def cmd_encode(args):
    from encoder import encode_zip_to_qr
    encode_zip_to_qr(
        zip_path=args.zip_file,
        output_dir=args.output_dir,
        chunk_size=args.chunk_size,
        ecc=ECC_MAP[args.ecc],
        box_size=args.box_size,
        border=args.border,
        add_label=not args.no_label,
    )


def cmd_decode(args):
    from decoder import collect_images, decode_qr_to_zip
    images = collect_images(args.images, args.dir)
    if not images:
        print("Error: no images provided. Use positional args or --dir <directory>.")
        sys.exit(1)
    ok = decode_qr_to_zip(images, args.output)
    sys.exit(0 if ok else 1)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="app.py",
        description="Convert a ZIP file to QR codes and reconstruct it from photos.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=EPILOG,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # ── encode ──────────────────────────────────────────────────────────────
    enc = sub.add_parser("encode", help="ZIP file -> QR code images")
    enc.add_argument("zip_file", help="Input file (any binary, not just ZIP)")
    enc.add_argument(
        "--output-dir", "-o", default="./qrcodes",
        help="Directory to write QR images into (default: ./qrcodes)",
    )
    enc.add_argument(
        "--chunk-size", "-c", type=int, default=1000,
        metavar="BYTES",
        help="Raw bytes per QR code (default: 1000). Lower = easier to scan.",
    )
    enc.add_argument(
        "--ecc", "-e", choices=["L", "M", "Q", "H"], default="M",
        help="Error correction level (default: M)",
    )
    enc.add_argument(
        "--box-size", type=int, default=10,
        help="Pixels per QR module (default: 10)",
    )
    enc.add_argument(
        "--border", type=int, default=4,
        help="Quiet-zone border width in modules (default: 4)",
    )
    enc.add_argument(
        "--no-label", action="store_true",
        help="Omit the sequence label below each QR code",
    )
    enc.set_defaults(func=cmd_encode)

    # ── decode ──────────────────────────────────────────────────────────────
    dec = sub.add_parser("decode", help="QR code images -> ZIP file")
    dec.add_argument(
        "images", nargs="*", metavar="IMAGE",
        help="QR code image files (PNG/JPG/etc). May be combined with --dir.",
    )
    dec.add_argument(
        "--dir", "-d", metavar="DIR",
        help="Directory containing QR code images (scans all PNG/JPG files)",
    )
    dec.add_argument(
        "--output", "-o", default="output.zip",
        help="Output file path (default: output.zip)",
    )
    dec.set_defaults(func=cmd_decode)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
