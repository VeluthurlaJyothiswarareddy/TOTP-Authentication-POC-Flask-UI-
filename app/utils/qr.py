"""
QR code generation: provisioning URI -> PNG bytes -> base64 data URL for HTML <img src>.
"""
import base64
import io

import qrcode
from qrcode.constants import ERROR_CORRECT_M


def provisioning_uri_to_data_url(uri: str, box_size: int = 8) -> str:
    """
    Render otpauth URI as a PNG QR code and return a base64 data URL.
    """
    qr = qrcode.QRCode(
        version=1,
        error_correction=ERROR_CORRECT_M,
        box_size=box_size,
        border=2,
    )
    qr.add_data(uri)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"
