"""Sealed settings (plug-in API 1.36, DASH-886): a password Starboard keeps for an app, encrypted at rest.

Navidrome has no API key: its Subsonic API signs in with a user's password. Starboard keeps the admin password the
person gives on the plug-in's settings form (behind the Starboard password gate), and never in plain text:

- AES-GCM (the cryptography library, in Starboard's image) with a 256-bit key made once with os.urandom and kept
  owner-only in Starboard's data folder (sealed-key). A fresh 96-bit nonce for every seal. The plug-in's id and the
  setting's key are bound in as associated data, so a sealed value copied to another plug-in or setting does not open.
- The key file is opened with O_NOFOLLOW and must be a plain 32-byte file; anything else is refused, never replaced.
- A value that does not open (another computer's key, a changed file) opens to "", so the app says it has no
  password yet, and the person gives it again.
- The library is loaded only when a value is sealed or opened, never at rest.
"""
import base64
import os
import stat

KEY_FILE = "sealed-key"
PREFIX = "sealed:1:"
KEY_BYTES = 32


class SealError(Exception):
    """Starboard cannot seal here: no cryptography library, or the key file is not a plain file."""


def _aead():
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError:
        raise SealError("This Starboard cannot keep a password encrypted: its image has no cryptography library") from None
    return AESGCM


def _read_key(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except FileNotFoundError:
        return None
    except OSError:
        raise SealError("Starboard's key for kept passwords is not a plain file") from None
    try:
        st = os.fstat(fd)
        raw = os.read(fd, KEY_BYTES + 1)
    finally:
        os.close(fd)
    if not stat.S_ISREG(st.st_mode) or len(raw) != KEY_BYTES:
        raise SealError("Starboard's key for kept passwords is not a plain file")
    return raw


def _key(data_dir, make):
    path = os.path.join(data_dir, KEY_FILE)
    key = _read_key(path)
    if key is None and make:
        key = os.urandom(KEY_BYTES)
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        except FileExistsError:
            return _read_key(path)
        with os.fdopen(fd, "wb") as f:
            f.write(key)
    return key


def _bound(pid, key):
    return f"starboard-sealed:{pid}:{key}".encode()


def seal(data_dir, pid, key, text):
    """The text, encrypted, as "sealed:1:<base64 of nonce and ciphertext>"."""
    aead = _aead()
    nonce = os.urandom(12)
    box = aead(_key(data_dir, True)).encrypt(nonce, str(text).encode("utf-8"), _bound(pid, key))
    return PREFIX + base64.b64encode(nonce + box).decode("ascii")


def is_sealed(value):
    return isinstance(value, str) and value.startswith(PREFIX)


def unseal(data_dir, pid, key, value):
    """The text, or "" when the value is not sealed or does not open here."""
    if not is_sealed(value):
        return ""
    k = _key(data_dir, False)
    if not k:
        return ""
    try:
        raw = base64.b64decode(value[len(PREFIX):], validate=True)
    except ValueError:
        return ""
    if len(raw) < 12 + 16:
        return ""
    from cryptography.exceptions import InvalidTag
    try:
        return _aead()(k).decrypt(raw[:12], raw[12:], _bound(pid, key)).decode("utf-8")
    except (InvalidTag, UnicodeDecodeError):
        return ""
