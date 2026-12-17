"""Current Windows user only. No account session or password is persisted."""

import ctypes as c
import os
import re
from ctypes import wintypes as w
from pathlib import Path

path = Path(os.environ["LOCALAPPDATA"]) / "AirCapsule" / "device.dpapi"


class Blob(c.Structure):
    _fields_ = [("size", w.DWORD), ("ptr", c.c_void_p)]


def crypt(data, protect):
    buf = c.create_string_buffer(data)
    src = Blob(len(data), c.addressof(buf))
    dst = Blob()
    api = c.WinDLL("crypt32", use_last_error=True)
    fn = api.CryptProtectData if protect else api.CryptUnprotectData
    if not fn(c.byref(src), None, None, None, None, 1, c.byref(dst)):
        raise c.WinError(c.get_last_error())
    try:
        return c.string_at(dst.ptr, dst.size)
    finally:
        c.memset(dst.ptr, 0, dst.size)
        c.windll.kernel32.LocalFree(c.c_void_p(dst.ptr))


def read():
    key = crypt(path.read_bytes(), False).decode("ascii")
    if not re.fullmatch("[a-fA-F0-9]{32}", key):
        raise ValueError("invalid key")
    return key


def store(key):
    if not re.fullmatch("[a-fA-F0-9]{32}", key):
        raise ValueError("invalid key")
    path.parent.mkdir(exist_ok=True)
    encrypted = crypt(key.encode("ascii"), True)
    if crypt(encrypted, False).decode() != key:
        raise ValueError("roundtrip")
    tmp = path.with_suffix(".new")
    tmp.write_bytes(encrypted)
    os.replace(tmp, path)
    if read() != key:
        raise ValueError("verification")
