"""Pack companion/src into companion/chromy.crx, or check the packed file.

    python3 companion/pack.py pack <private key.pem>   needs openssl; the key stays outside the repository
    python3 companion/pack.py check                    the .crx holds exactly companion/src, signed by the pinned key
"""
import hashlib
import io
import json
import pathlib
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
SRC, CRX, ID = HERE / "src", HERE / "chromy.crx", HERE / "id.txt"
PREFIX = b"CRX3 SignedData\0"


def sources() -> dict[str, bytes]:
    files = {p.relative_to(SRC).as_posix(): p.read_bytes() for p in sorted(SRC.rglob("*")) if p.is_file()}
    for name, data in files.items():
        if not name.endswith(".png") and b"\r" in data:
            sys.exit(f"{name} has Windows line endings: the packed file would differ from the repository")
    return files


def varint(n: int) -> bytes:
    out = b""
    while n > 0x7F:
        out, n = out + bytes([n & 0x7F | 0x80]), n >> 7
    return out + bytes([n])


def field(number: int, data: bytes) -> bytes:
    return varint(number << 3 | 2) + varint(len(data)) + data


def fields(buf: bytes) -> dict[int, bytes]:
    """Length-delimited fields of a protobuf message; the first of each number."""
    out, i = {}, 0

    def read() -> int:
        nonlocal i
        value = shift = 0
        while True:
            byte = buf[i]
            i += 1
            value |= (byte & 0x7F) << shift
            shift += 7
            if not byte & 0x80:
                return value

    while i < len(buf):
        key, length = read(), read()
        assert key & 7 == 2, "unexpected field type"
        out.setdefault(key >> 3, buf[i:i + length])
        i += length
    return out


def extension_id(spki: bytes) -> str:
    return "".join(chr(97 + n) for b in hashlib.sha256(spki).digest()[:16] for n in (b >> 4, b & 15))


def pack(key: str) -> None:
    files = sources()
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            info = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            archive.writestr(info, data)
    payload = packed.getvalue()
    spki = subprocess.run(["openssl", "pkey", "-in", key, "-pubout", "-outform", "DER"],
                          check=True, capture_output=True).stdout
    signed = field(1, hashlib.sha256(spki).digest()[:16])
    signature = subprocess.run(["openssl", "dgst", "-sha256", "-sign", key], check=True, capture_output=True,
                               input=PREFIX + struct.pack("<I", len(signed)) + signed + payload).stdout
    header = field(2, field(1, spki) + field(2, signature)) + field(10000, signed)
    CRX.write_bytes(b"Cr24" + struct.pack("<II", 3, len(header)) + header + payload)
    ID.write_text(extension_id(spki) + "\n", encoding="ascii", newline="\n")
    check()


def check() -> None:
    data = CRX.read_bytes()
    assert data[:4] == b"Cr24" and struct.unpack("<I", data[4:8])[0] == 3, "not a CRX3 file"
    size = struct.unpack("<I", data[8:12])[0]
    header, payload = fields(data[12:12 + size]), data[12 + size:]
    proof, signed = fields(header[2]), header[10000]
    spki, signature = proof[1], proof[2]
    found, pinned = extension_id(spki), ID.read_text(encoding="ascii").strip()
    assert found == pinned, f"signed by {found}, expected {pinned}"
    assert fields(signed)[1] == hashlib.sha256(spki).digest()[:16], "the id in the header is not the key's"

    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        inside = {name: archive.read(name) for name in archive.namelist()}
    files = sources()
    different = sorted(n for n in inside.keys() | files.keys() if inside.get(n) != files.get(n))
    assert not different, f"chromy.crx is not companion/src, pack it again: {different}"
    version = json.loads(files["manifest.json"])["version"]

    if shutil.which("openssl"):
        with tempfile.TemporaryDirectory() as tmp:
            der, sig = pathlib.Path(tmp, "key.der"), pathlib.Path(tmp, "sig")
            der.write_bytes(spki)
            sig.write_bytes(signature)
            subprocess.run(["openssl", "dgst", "-sha256", "-verify", str(der), "-keyform", "DER", "-signature", str(sig)],
                           check=True, capture_output=True,
                           input=PREFIX + struct.pack("<I", len(signed)) + signed + payload)
        verified = "signature valid"
    else:
        verified = "signature not checked, no openssl"
    print(f"chromy.crx: {found} {version}, {len(files)} files, {verified}")


if __name__ == "__main__":
    pack(sys.argv[2]) if sys.argv[1] == "pack" else check()
