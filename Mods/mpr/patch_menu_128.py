"""Build a separate MPR Win64 menu archive with a 128-player limit."""

import argparse
import copy
import hashlib
import io
from pathlib import Path
import struct
import zipfile


MENU = "External/FlashMenu/mainMenu.swf"
BEFORE = "c88cf696ef72134a8c3ece4521531c9884f9a7a918706f578c319b8d986593e0"
AFTER = "72eefcfdb504bc9dc6b6eb33609834ff06f892db2c55e20d86b8479039b7a3d0"

# [CHOSEN, not recovered] AVM1 integer operands in the uncompressed MPR movie.
# The map size in addMapToMapList selects the layout and stays at 16.
CHANGES = (
    (468176, 16),   # createDefaultTraining: setMaxBots
    (468211, 16),   # createDefaultTraining: setMaxPlayers
    (468525, 16),   # createDefaultTraining: setCoopBotCount
    (468929, 16),   # setSingleplayerSettings: setMaxBots
    (468964, 16),   # setSingleplayerSettings: setMaxPlayers
    (1333515, 64),  # Multiplayer maxPlayers.topValue
    (1339070, 32),  # Co-op maxPlayers.topValue
)


def patch_movie(data):
    digest = hashlib.sha256(data).hexdigest()
    if digest != BEFORE:
        raise ValueError(f"unsupported input {MENU} SHA256 {digest}")
    movie = bytearray(data)
    for offset, expected in CHANGES:
        value, = struct.unpack_from("<I", movie, offset)
        if value != expected:
            raise ValueError(f"expected {expected} at offset {offset}, found {value}")
        struct.pack_into("<I", movie, offset, 128)
    if hashlib.sha256(movie).hexdigest() != AFTER:
        raise ValueError("patched movie failed SHA256 verification")
    return movie


def build_archive(source):
    """Validate the source and build the menu in memory before opening the output."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(source) as original:
        if original.namelist().count(MENU) != 1:
            raise ValueError(f"expected exactly one {MENU} in {source}")
        movie = patch_movie(original.read(MENU))
        with zipfile.ZipFile(buffer, "w") as patched:
            patched.comment = original.comment
            for entry in original.infolist():
                data = movie if entry.filename == MENU else original.read(entry)
                patched.writestr(copy.copy(entry), data, compresslevel=9)
    with zipfile.ZipFile(buffer) as result:
        if result.testzip() is not None or result.read(MENU) != movie:
            raise ValueError("output archive failed verification")
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="original MPR mpr_chinese_menu.zip")
    parser.add_argument("output", type=Path, help="new ZIP path, must not exist")
    args = parser.parse_args()
    try:
        archive = build_archive(args.source)
        with args.output.open("xb") as output:
            output.write(archive)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        parser.error(str(error))
    print(f"{AFTER}  {MENU}")
    print(f"{hashlib.sha256(archive).hexdigest()}  {args.output}")


if __name__ == "__main__":
    main()
