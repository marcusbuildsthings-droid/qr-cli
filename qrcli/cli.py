"""QR Code Generator & Reader CLI."""
import json
import sys
import click
import qrcode
from qrcode.constants import ERROR_CORRECT_L, ERROR_CORRECT_M, ERROR_CORRECT_Q, ERROR_CORRECT_H

from . import __version__

EC_MAP = {"L": ERROR_CORRECT_L, "M": ERROR_CORRECT_M, "Q": ERROR_CORRECT_Q, "H": ERROR_CORRECT_H}


def _make_qr(data, error_correction="M", box_size=10, border=4):
    """Create a QR code object."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=EC_MAP.get(error_correction.upper(), ERROR_CORRECT_M),
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)
    return qr


@click.group()
@click.version_option(__version__, prog_name="qr-cli")
def cli():
    """QR Code Generator & Reader CLI."""
    pass


@cli.command()
@click.argument("data")
@click.option("-o", "--output", help="Output file path (PNG, SVG, or terminal)")
@click.option("-s", "--size", default=10, help="Box size in pixels (default: 10)")
@click.option("-b", "--border", default=4, help="Border size in boxes (default: 4)")
@click.option("-e", "--error-correction", default="M", type=click.Choice(["L", "M", "Q", "H"], case_sensitive=False), help="Error correction level")
@click.option("--json", "as_json", is_flag=True, help="JSON output with metadata")
@click.option("--invert", is_flag=True, help="Invert colors (light on dark terminals)")
def generate(data, output, size, border, error_correction, as_json, invert):
    """Generate a QR code from text or URL.
    
    Examples:
      qr generate "https://example.com"
      qr generate "Hello World" -o hello.png
      qr generate "data" -o code.svg
      qr generate "wifi" --error-correction H
    """
    qr = _make_qr(data, error_correction, size, border)
    
    if output:
        ext = output.rsplit(".", 1)[-1].lower() if "." in output else "png"
        if ext == "svg":
            import qrcode.image.svg
            factory = qrcode.image.svg.SvgPathImage
            img = qr.make_image(image_factory=factory)
            img.save(output)
        else:
            img = qr.make_image(fill_color="black", back_color="white")
            img.save(output)
        
        if as_json:
            click.echo(json.dumps({
                "data": data,
                "output": output,
                "format": ext,
                "version": qr.version,
                "error_correction": error_correction.upper(),
                "box_size": size,
                "border": border,
                "modules": qr.modules_count,
            }, indent=2))
        else:
            click.echo(f"Saved QR code to {output} (version {qr.version}, {qr.modules_count}x{qr.modules_count} modules)")
    else:
        # Terminal output using Unicode block characters
        matrix = qr.get_matrix()
        lines = []
        BLOCK = "██"
        SPACE = "  "
        if invert:
            BLOCK, SPACE = SPACE, BLOCK
        
        for row in matrix:
            line = "".join(BLOCK if cell else SPACE for cell in row)
            lines.append(line)
        
        if as_json:
            click.echo(json.dumps({
                "data": data,
                "version": qr.version,
                "error_correction": error_correction.upper(),
                "modules": qr.modules_count,
                "terminal_output": "\n".join(lines),
            }, indent=2))
        else:
            click.echo("\n".join(lines))


@cli.command()
@click.argument("image_path")
@click.option("--json", "as_json", is_flag=True, help="JSON output")
def read(image_path, as_json):
    """Read/decode a QR code from an image file.
    
    Examples:
      qr read photo.png
      qr read screenshot.jpg --json
    """
    try:
        from pyzbar.pyzbar import decode as pyzbar_decode
        from PIL import Image
        img = Image.open(image_path)
        results = pyzbar_decode(img)
        if not results:
            click.echo("No QR code found in image.", err=True)
            sys.exit(1)
        
        decoded = []
        for r in results:
            d = r.data.decode("utf-8", errors="replace")
            decoded.append({"data": d, "type": r.type, "rect": {"x": r.rect.left, "y": r.rect.top, "w": r.rect.width, "h": r.rect.height}})
        
        if as_json:
            click.echo(json.dumps({"file": image_path, "count": len(decoded), "results": decoded}, indent=2))
        else:
            for d in decoded:
                click.echo(d["data"])
    except ImportError:
        # Fallback: try using zbarimg CLI
        import subprocess
        try:
            result = subprocess.run(["zbarimg", "--quiet", "--raw", image_path], capture_output=True, text=True, timeout=10)
            if result.returncode == 0 and result.stdout.strip():
                data = result.stdout.strip()
                if as_json:
                    click.echo(json.dumps({"file": image_path, "count": 1, "results": [{"data": data, "type": "QR-Code"}]}, indent=2))
                else:
                    click.echo(data)
            else:
                click.echo("No QR code found (install pyzbar or zbar for reading: pip install pyzbar)", err=True)
                sys.exit(1)
        except FileNotFoundError:
            click.echo("QR reading requires pyzbar (pip install pyzbar) or zbar CLI (brew install zbar)", err=True)
            sys.exit(1)


@cli.command()
@click.argument("text")
@click.option("-t", "--type", "qr_type", default="url", type=click.Choice(["url", "wifi", "email", "phone", "sms", "geo", "vcard", "text"]), help="QR content type")
@click.option("--ssid", help="WiFi SSID")
@click.option("--password", help="WiFi password")
@click.option("--security", default="WPA", type=click.Choice(["WPA", "WEP", "nopass"]), help="WiFi security type")
@click.option("--name", help="Contact name (vcard)")
@click.option("--subject", help="Email subject")
@click.option("--body", help="Email/SMS body")
@click.option("-o", "--output", help="Output file")
@click.option("--json", "as_json", is_flag=True, help="JSON output with encoded string")
def encode(text, qr_type, ssid, password, security, name, subject, body, output, as_json):
    """Encode structured data as QR code.
    
    Examples:
      qr encode "https://example.com" -t url
      qr encode "" -t wifi --ssid MyNetwork --password secret
      qr encode "user@example.com" -t email --subject "Hello"
      qr encode "+1234567890" -t phone
      qr encode "37.7749,-122.4194" -t geo
    """
    if qr_type == "wifi":
        encoded = f"WIFI:T:{security};S:{ssid or text};P:{password or ''};;",
        encoded = encoded[0]
    elif qr_type == "email":
        parts = [f"mailto:{text}"]
        params = []
        if subject:
            params.append(f"subject={subject}")
        if body:
            params.append(f"body={body}")
        if params:
            parts.append("?" + "&".join(params))
        encoded = "".join(parts)
    elif qr_type == "phone":
        encoded = f"tel:{text}"
    elif qr_type == "sms":
        encoded = f"smsto:{text}"
        if body:
            encoded += f":{body}"
    elif qr_type == "geo":
        encoded = f"geo:{text}"
    elif qr_type == "vcard":
        n = name or text
        encoded = f"BEGIN:VCARD\nVERSION:3.0\nFN:{n}\nTEL:{text}\nEND:VCARD"
    else:
        encoded = text
    
    if as_json:
        click.echo(json.dumps({"type": qr_type, "input": text, "encoded": encoded}, indent=2))
        return
    
    # Generate QR with the encoded data
    from click import Context
    ctx = click.Context(generate)
    ctx.invoke(generate, data=encoded, output=output, size=10, border=4, error_correction="M", as_json=False, invert=False)


@cli.command(name="types")
def list_types():
    """List supported QR content types and their formats."""
    types = [
        ("url", "Plain URL", "https://example.com"),
        ("wifi", "WiFi network", "WIFI:T:WPA;S:SSID;P:pass;;"),
        ("email", "Email address", "mailto:user@example.com?subject=Hi"),
        ("phone", "Phone number", "tel:+1234567890"),
        ("sms", "SMS message", "smsto:+1234567890:Hello"),
        ("geo", "Geographic location", "geo:37.7749,-122.4194"),
        ("vcard", "Contact card", "BEGIN:VCARD...END:VCARD"),
        ("text", "Plain text", "Any text content"),
    ]
    click.echo("Supported QR content types:\n")
    for name, desc, example in types:
        click.echo(f"  {name:8s}  {desc:25s}  {example}")


def main():
    cli()


if __name__ == "__main__":
    main()
