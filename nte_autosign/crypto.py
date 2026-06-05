from __future__ import annotations

import base64
import hashlib

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


def aes_ecb_base64(text: str, aes_key: bytes) -> str:
    encryptor = Cipher(algorithms.AES(aes_key), modes.ECB()).encryptor()
    encrypted = encryptor.update(_pkcs7_pad(text.encode("utf-8"))) + encryptor.finalize()
    return base64.b64encode(encrypted).decode("ascii")


def build_sign(params: dict[str, str], app_key: str) -> str:
    raw = "".join(str(params[key]) for key in sorted(params) if key != "sign") + app_key
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def _pkcs7_pad(data: bytes) -> bytes:
    padding = 16 - (len(data) % 16)
    return data + bytes([padding]) * padding
