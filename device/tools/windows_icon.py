"""Înlocuiește doar resursele de pictogramă din executabilul Electron distribuit.

Păstrează structura PE și dimensiunea fișierului. Fără Wine sau pachete pip;
același cod rulează în instalatorul Windows. Nu păstrează o semnătură de editor
pentru un executabil modificat; aplicația GetFit rămâne nesemnată comercial.
"""

import struct
from pathlib import Path


def icon_images(icon):
    data = Path(icon).read_bytes()
    reserved, kind, count = struct.unpack_from("<HHH", data)
    if reserved or kind != 1:
        raise ValueError("Fișier ICO nevalid.")
    result = {}
    for i in range(count):
        width, height, colors, _reserved, planes, bits, size, offset = struct.unpack_from(
            "<BBBBHHII", data, 6 + i * 16
        )
        if offset + size > len(data):
            raise ValueError("ICO incomplet.")
        result[(width or 256, height or 256)] = (data[offset : offset + size], colors, planes, bits)
    return result


def resources(data):
    if data[:2] != b"MZ":
        raise ValueError("Executabil PE nevalid.")
    pe = struct.unpack_from("<I", data, 60)[0]
    if data[pe : pe + 4] != b"PE\0\0":
        raise ValueError("Antet PE nevalid.")
    count = struct.unpack_from("<H", data, pe + 6)[0]
    optional = pe + 24
    optional_size = struct.unpack_from("<H", data, pe + 20)[0]
    magic = struct.unpack_from("<H", data, optional)[0]
    directory = optional + (112 if magic == 0x20B else 96 if magic == 0x10B else 0)
    if directory == optional:
        raise ValueError("Format PE necunoscut.")
    sections = []
    for i in range(count):
        entry = optional + optional_size + i * 40
        virtual_size, virtual_address, raw_size, raw_offset = struct.unpack_from("<IIII", data, entry + 8)
        sections.append((virtual_address, max(virtual_size, raw_size), raw_offset))

    def file_offset(rva):
        for address, size, offset in sections:
            if address <= rva < address + size:
                return offset + rva - address
        raise ValueError("Resursă PE în afara secțiunilor.")

    root = file_offset(struct.unpack_from("<I", data, directory + 16)[0])
    result = []

    def walk(offset, path=()):
        named, ids = struct.unpack_from("<HH", data, root + offset + 12)
        for i in range(named + ids):
            name, child = struct.unpack_from("<II", data, root + offset + 16 + i * 8)
            if name & 0x80000000:
                name = "named"
            if child & 0x80000000:
                walk(child & 0x7FFFFFFF, path + (name,))
            else:
                entry = root + child
                rva, size = struct.unpack_from("<II", data, entry)
                result.append(
                    {"path": path + (name,), "offset": file_offset(rva), "size": size, "entry": entry}
                )

    walk(0)
    return result, optional, directory


def patch_executable_icon(executable, icon):
    path = Path(executable)
    data = bytearray(path.read_bytes())
    images = icon_images(icon)
    entries, optional, directory = resources(data)
    groups = [r for r in entries if r["path"][0] == 14]
    if not groups:
        raise ValueError("Executabilul nu are o pictogramă de aplicație.")
    replacements = []
    for group in groups:
        pos = group["offset"]
        reserved, kind, count = struct.unpack_from("<HHH", data, pos)
        if reserved or kind != 1 or 6 + count * 14 > group["size"]:
            raise ValueError("Grup ICO nevalid în PE.")
        for i in range(count):
            entry = pos + 6 + i * 14
            width, height, _colors, _r, _planes, _bits, _size, resource_id = struct.unpack_from(
                "<BBBBHHIH", data, entry
            )
            size_key = (width or 256, height or 256)
            if size_key not in images:
                raise ValueError("Lipsește dimensiunea ICO: " + str(size_key))
            raw, colors, planes, bits = images[size_key]
            target = next(
                (
                    r
                    for r in entries
                    if r["path"][:2] == (3, resource_id) and r["path"][2] == group["path"][2]
                ),
                None,
            )
            if not target or len(raw) > target["size"]:
                raise ValueError("Pictograma depășește spațiul alocat în executabil.")
            replacements.append((target, entry, raw, colors, planes, bits))
    for target, group_entry, raw, colors, planes, bits in replacements:
        start = target["offset"]
        data[start : start + target["size"]] = raw + b"\0" * (target["size"] - len(raw))
        struct.pack_into("<I", data, target["entry"] + 4, len(raw))
        struct.pack_into("<BBHHI", data, group_entry + 2, colors, 0, planes, bits, len(raw))
    # O resursă modificată nu trebuie prezentată ca având semnătura originală.
    struct.pack_into("<II", data, directory + 32, 0, 0)
    struct.pack_into("<I", data, optional + 64, 0)
    path.write_bytes(data)
