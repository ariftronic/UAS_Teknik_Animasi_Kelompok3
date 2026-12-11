"""Salin entri FLA dan bangun ulang direktori ZIP setelah memeriksa CRC."""
import struct
import zlib
from zipfile import ZIP_DEFLATED, ZipFile

from fla_ke_json import FLA, ROOT


def entries(data):
    offset = 0
    while data[offset:offset + 4] == b"PK\x03\x04":
        _, flags, method, _, _, crc, size, raw_size, name_len, extra_len = struct.unpack_from("<5H3I2H", data, offset + 4)
        start = offset + 30
        name = data[start:start + name_len].decode("utf-8" if flags & 0x800 else "cp437")
        start += name_len + extra_len
        if method == 8:
            decoder = zlib.decompressobj(-15)
            payload = decoder.decompress(data[start:start + size] if size else data[start:])
            assert decoder.eof, name
            size = size or len(data) - start - len(decoder.unused_data)
        elif method == 0 and not flags & 8:
            payload = data[start:start + size]
        else:
            raise ValueError(f"Metode ZIP tidak didukung: {name}")
        offset = start + size
        if flags & 8:
            if data[offset:offset + 4] == b"PK\x07\x08":
                offset += 4
            crc, stored_size, raw_size = struct.unpack_from("<3I", data, offset)
            assert size == stored_size, name
            offset += 12
        assert len(payload) == raw_size and zlib.crc32(payload) == crc, name
        yield name, payload
    assert data[offset:offset + 4] in (b"PK\x01\x02", b"PK\x05\x06"), offset


if __name__ == "__main__":
    recovered = dict(entries(FLA.read_bytes()))
    assert "DOMDocument.xml" in recovered and any(n.startswith("LIBRARY/") for n in recovered)
    target = ROOT / "out/One_For_All_Sumber_Pulih.fla"
    assert target.resolve() != FLA.resolve()
    with ZipFile(target, "w", ZIP_DEFLATED) as archive:
        for name, payload in recovered.items():
            archive.writestr(name, payload)
    with ZipFile(target) as archive:
        assert archive.testzip() is None
    print(f"{len(recovered)} entri terverifikasi: {target.name}")
