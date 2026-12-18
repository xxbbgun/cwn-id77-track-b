import base64
import csv
import datetime as dt
import hashlib
import io

from PIL import Image

from .prompt import NONCE, SYSTEM_PROMPT, USER_TEXT, MAX_TOKENS, IMAGE_SIZE


def utc_iso_ms(t=None):
    t = dt.datetime.now(dt.timezone.utc) if t is None else dt.datetime.fromtimestamp(t, dt.timezone.utc)
    return t.strftime("%Y-%m-%dT%H:%M:%S.") + f"{t.microsecond // 1000:03d}Z"


def order_ids(manifest_csv):
    ids = [r["id"] for r in csv.DictReader(open(manifest_csv))]
    return sorted(ids, key=lambda i: hashlib.sha256(f"{NONCE}:{i}".encode()).hexdigest())


def model_image(path_or_bytes):
    """Long side 384 bicubic, JPEG q95 — same as web/lib/image.ts."""
    im = Image.open(io.BytesIO(path_or_bytes) if isinstance(path_or_bytes, (bytes, bytearray)) else path_or_bytes).convert("RGB")
    s = IMAGE_SIZE / max(im.size)
    if s != 1:
        im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.BICUBIC)
    return im


def image_data_url(path_or_bytes):
    buf = io.BytesIO()
    model_image(path_or_bytes).save(buf, format="JPEG", quality=95)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def chat_body(model, data_url, stream=False):
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": [{"type": "image_url", "image_url": {"url": data_url}}, {"type": "text", "text": USER_TEXT}]},
        ],
        "temperature": 0, "max_tokens": MAX_TOKENS, "logprobs": True, "top_logprobs": 1,
    }
    if stream:
        body["stream"] = True
        body["stream_options"] = {"include_usage": True}
    return body
