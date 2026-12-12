"""Give the MPR Win64 LAV-25 the same command rose layout as the Abrams."""

import argparse
from pathlib import Path
import zipfile


ROLES = ("Squad", "SquadLeader", "Commander")
LAV_VIEWS = (40100, 40101, 40102)


def patch_rose(data, role):
    """Keep the regular middle button out of views with a dedicated center control."""
    text = data.decode("ascii")
    parent = f"Mpr{role}Outside35102"
    rose = f"hudBuilder.createSplitNode\t\t{parent} {role}Rose\r\n"
    rim = "hudBuilder.setNodeLogicShowVariable OR GuiIndex 35102\r\n"
    if text.count(rose) != 1 or text.count(rim) != 1:
        raise ValueError(f"unexpected or already patched {role} rose")

    # Nested NOT nodes exclude each view. The rim includes those same views with OR.
    gates = ""
    views = ""
    for index in LAV_VIEWS:
        child = f"Mpr{role}Outside{index}"
        gates += f"hudBuilder.createSplitNode {parent} {child}\r\n"
        gates += f"hudBuilder.setNodeLogicShowVariable NOT GuiIndex {index}\r\n\r\n"
        views += f"hudBuilder.setNodeLogicShowVariable OR GuiIndex {index}\r\n"
        parent = child
    text = text.replace(rose, gates + rose.replace("35102", str(LAV_VIEWS[-1])))
    return text.replace(rim, rim + views).encode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="original mpr_combat_hud_server.zip")
    parser.add_argument("output", type=Path, help="new ZIP path, must not exist")
    args = parser.parse_args()
    with zipfile.ZipFile(args.source) as source:
        changes = {}
        for role in ROLES:
            name = f"hud/hudsetup/communication/hudelements{role.lower()}comm.con"
            changes[name] = patch_rose(source.read(name), role)
        with zipfile.ZipFile(args.output, "x") as output:
            output.comment = source.comment
            for entry in source.infolist():
                data = changes[entry.filename] if entry.filename in changes else source.read(entry)
                output.writestr(entry, data, compresslevel=9)


if __name__ == "__main__":
    main()
