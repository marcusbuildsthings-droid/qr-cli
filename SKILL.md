# qr-cli — QR Code Generator & Reader

## Quick Reference

| Command | Description |
|---------|-------------|
| `qr generate TEXT` | Generate QR code (terminal or file) |
| `qr generate TEXT -o FILE` | Save as PNG or SVG |
| `qr read IMAGE` | Decode QR from image file |
| `qr encode TEXT -t TYPE` | Encode structured data (wifi/email/phone/sms/geo/vcard) |
| `qr types` | List supported content types |

## Common Patterns

```bash
# Generate QR for URL, display in terminal
qr generate "https://example.com"

# Save QR as PNG
qr generate "https://example.com" -o qr.png

# WiFi QR code
qr encode "" -t wifi --ssid "NetworkName" --password "pass123"

# Read QR from screenshot
qr read screenshot.png --json

# High error correction for printed codes
qr generate "data" -e H -o label.png
```

## JSON Output

All commands support `--json` for machine-readable output.

## Install

```bash
pip install qr-cli-tool
pip install qr-cli-tool[read]  # for QR reading
```

## Error Correction Levels

- **L** — ~7% recovery (smallest QR)
- **M** — ~15% recovery (default)
- **Q** — ~25% recovery
- **H** — ~30% recovery (largest QR, most robust)
