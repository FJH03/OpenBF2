#!/usr/bin/env python3
"""Import and validate the public BF2.exe client review ledger.

    python3 tools/tracks/client_ledger.py --import TABLE.tsv --reviewed COMMIT
    python3 tools/tracks/client_ledger.py [--check]

The import is an allowlist projection of a quoted TSV, not a source scan. Only
FIELDS reach the public CSV. Without --import, read the CSV and regenerate its
summary; --check validates and compares without writing. Standard library only.
"""

import argparse
import csv
import difflib
from pathlib import Path
import re
import sys

REPO = Path(__file__).resolve().parents[2]
FIELDS = ["image", "address", "size", "symbol", "file", "status", "commit", "kind", "server"]
KINDS = {
    "same": "与配对的专用服务器函数相同。",
    "layout": "差异来自对象布局。",
    "minor": "与配对的服务器函数存在较小差异。",
    "diff": "与配对的服务器函数存在较大差异。",
    "stub": "配对的专用服务器函数是空桩，客户端函数有具体实现。",
    "ded-extra": "专用服务器函数比客户端函数执行更多操作。",
    "lib": "库或编译器代码。",
    "unmatched": "未找到配对的专用服务器函数，不能据此判定为客户端专用代码。",
}
STATUSES = {
    "none": "无需审查客户端特有行为（same、layout 或 lib）。",
    "todo": "尚未审查。",
    "present": "源码已包含客户端行为。",
    "gap": "源码中缺少相应客户端行为或行为有差异。",
    "deliberate": "源码有意保留差异，审查记录中附有引用。",
    "cannot-tell": "对比后仍无法判定。",
    "client-tu": "按客户端专用文件整体计入覆盖，未逐个比对。",
    "skipped": "所属分组抽样后跳过，未逐个核实。",
}
VERDICTS = frozenset(STATUSES) - {"none", "todo"}
COMPARED = ("present", "gap", "deliberate", "cannot-tell")
ADDRESS = re.compile(r"0x[0-9A-F]{8}\Z")
COMMIT = re.compile(r"[0-9a-f]{7,40}\Z")


def read_table(path, required, delimiter=","):
    """Read a table, rejecting missing columns and malformed rows."""
    with Path(path).open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)) or not set(required) <= set(fields):
            raise ValueError(f"{path}: missing or duplicate columns (required: {', '.join(required)})")
        rows = list(reader)
    if any(None in row or any(v is None for v in row.values()) for row in rows):
        raise ValueError(f"{path}: malformed table row")
    return rows, fields


def validate(rows):
    """Validate the public format, address order and review-commit contract."""
    seen = set()
    previous = -1
    for row in rows:
        address = row["address"]
        if row["image"] != "BF2.exe" or not ADDRESS.fullmatch(address):
            raise ValueError(f"client ledger: invalid image/address {address!r}")
        value = int(address, 16)
        if value in seen:
            raise ValueError(f"client ledger: duplicate address {address}")
        if value < previous:
            raise ValueError(f"client ledger: addresses are not sorted at {address}")
        seen.add(value)
        previous = value
        if not re.fullmatch(r"[0-9]+", row["size"]):
            raise ValueError(f"client ledger: invalid size at {address}")
        if row["kind"] not in KINDS or row["status"] not in STATUSES:
            raise ValueError(f"client ledger: unknown kind or status at {address}")
        if row["status"] == "none" and row["kind"] not in ("same", "layout", "lib"):
            raise ValueError(f"client ledger: none requires same/layout/lib at {address}")
        if row["server"] and not ADDRESS.fullmatch(row["server"]):
            raise ValueError(f"client ledger: invalid server address at {address}")
        if ((row["status"] in VERDICTS) != bool(row["commit"]) or
                (row["commit"] and not COMMIT.fullmatch(row["commit"]))):
            raise ValueError(f"client ledger: invalid review commit at {address}")
        file = row["file"]
        if file and (file.startswith(("/", "absent")) or ":" in file or "\\" in file or
                     ".." in file.split("/")):
            raise ValueError(f"client ledger: invalid source path at {address}")


def load_ledger(path):
    rows, fields = read_table(path, FIELDS)
    if fields != FIELDS:
        raise ValueError(f"{path}: public client columns must be exactly {','.join(FIELDS)}")
    validate(rows)
    return rows


def import_table(path, reviewed):
    if not COMMIT.fullmatch(reviewed):
        raise ValueError("--reviewed must be a hexadecimal commit hash (7 to 40 characters)")
    rows, _ = read_table(path, ("pe", "size", "kind", "ded", "elf", "src", "status"), "\t")
    public = []
    for row in rows:
        clean = {key: "" if value == "-" else value for key, value in row.items()}
        source = clean["src"]
        file = "" if source.startswith("absent") else re.sub(r":\d+$", "", source)
        symbol = re.sub(r"^0x[0-9a-fA-F]+\s+", "", clean["elf"])
        public.append(dict(zip(FIELDS, ("BF2.exe", clean["pe"], clean["size"], symbol, file,
                                       clean["status"], reviewed if clean["status"] in VERDICTS else "",
                                       clean["kind"], clean["ded"]))))
    public.sort(key=lambda row: int(row["address"], 16))
    validate(public)
    return public


def write_ledger(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def table(headers, rows):
    """Render a GitHub Markdown table; numeric values use thousands separators."""
    def cell(value):
        text = f"{value:,}" if isinstance(value, int) else str(value)
        return text.replace("|", "\\|").replace("\n", " ")
    return ["| " + " | ".join(map(cell, headers)) + " |",
            "| " + " | ".join("---" for _ in headers) + " |",
            *["| " + " | ".join(map(cell, row)) + " |" for row in rows], ""]


def totals(rows):
    return len(rows), sum(int(row["size"]) for row in rows)


def breakdown(rows, key, values):
    return [(value, *totals([r for r in rows if r[key] == value])) for value in values]


def matrix(rows, first, values, second, columns):
    """Rows and bytes in each cell, including zero cells and marginal totals."""
    def count(subset):
        n, size = totals(subset)
        return f"{n:,} / {size:,}"
    out = []
    for value in values:
        subset = [r for r in rows if r[first] == value]
        out.append((value, *[count([r for r in subset if r[second] == c]) for c in columns], count(subset)))
    out.append(("合计", *[count([r for r in rows if r[second] == c]) for c in columns], count(rows)))
    return table([{"kind": "类别", "status": "状态"}.get(first, first), *columns, "合计"], out)


def review_commits(rows):
    return ", ".join(f"`{commit}`" for commit in sorted({r["commit"] for r in rows if r["commit"]})) or "未知"


def summary(rows):
    lines = ['<a id="client-program-ledger"></a>', "", "# 客户端程序函数清单", "",
             "由 `python3 tools/tracks/client_ledger.py` 生成，请勿手动编辑。"
             "导入的客户端审查表中每个 BF2.exe 函数占一行。", "",
             "`kind` 表示原版客户端函数与对应 bf2_w32ded.exe 函数的对比结果。"
             "`status` 记录源码审查结论，范围包括函数体是否存在及其具体行为。"
             f"各项结论针对 `commit` 所指的源码版本（{review_commits(rows)}），尚未计入后续修复。"
             "字节数按原版函数大小统计，与源码长度无关。", "",
             '<a id="columns"></a>', "", "## 字段", ""]
    lines += table(["字段", "含义"], [
        ("image", "原版程序，固定为 BF2.exe。"), ("address", "客户端函数入口地址，十六进制。"),
        ("size", "原版函数字节数，十进制。"),
        ("symbol", "已知时填写还原修饰名后的 Linux 服务器函数名，省略地址。"),
        ("file", "仓库内的源码路径，不含行号。未知或缺失时留空。"),
        ("status", "源码审查结论，定义见下文。"),
        ("commit", "审查结论对应的源码版本。none 和 todo 留空。"),
        ("kind", "客户端与专用服务器的对比结果，定义见下文。"),
        ("server", "配对的 bf2_w32ded.exe 函数入口地址，十六进制。未知时留空。")])
    lines += ['<a id="statuses"></a>', "", "## 审查状态", ""] + table(["状态", "含义"], STATUSES.items())
    lines += ['<a id="kinds"></a>', "", "## 对比类别", ""] + table(["类别", "含义"], KINDS.items())
    lines += ['<a id="rows-and-bytes-by-status"></a>', "", "## 按状态统计条目和字节数", ""]
    lines += table(["状态", "条目数", "字节数"], [*breakdown(rows, "status", STATUSES), ("合计", *totals(rows))])
    lines += ['<a id="rows-and-bytes-by-kind"></a>', "", "## 按类别统计条目和字节数", ""]
    lines += table(["类别", "条目数", "字节数"], [*breakdown(rows, "kind", KINDS), ("合计", *totals(rows))])
    lines += ['<a id="status-by-kind"></a>', "", "## 各类别的状态分布", "", "每格为“条目数 / 字节数”。", ""]
    lines += matrix(rows, "status", STATUSES, "kind", KINDS)
    return "\n".join(lines)


def check_text(path, expected):
    """Return false and print a short diff if a generated file is missing or stale."""
    path = Path(path)
    actual = path.read_text(encoding="utf-8") if path.exists() else ""
    if actual == expected:
        return True
    diff = list(difflib.unified_diff(actual.splitlines(), expected.splitlines(),
                                   fromfile=path.name, tofile="regenerated", lineterm=""))
    print("\n".join(diff[:35]), file=sys.stderr)
    if len(diff) > 35:
        print("... (diff truncated)", file=sys.stderr)
    return False


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--import", dest="import_path", type=Path)
    parser.add_argument("--reviewed")
    parser.add_argument("--ledger", type=Path, default=REPO / "docs/tracks/client/ledger.csv")
    parser.add_argument("--summary", type=Path, default=REPO / "docs/tracks/client/ledger-summary.md")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    if bool(args.import_path) != bool(args.reviewed) or (args.check and args.import_path):
        parser.error("--import and --reviewed must be used together, without --check")
    try:
        rows = import_table(args.import_path, args.reviewed) if args.import_path else load_ledger(args.ledger)
        expected = summary(rows)
        if args.check:
            return 0 if check_text(args.summary, expected) else 1
        if args.import_path:
            write_ledger(args.ledger, rows)
        args.summary.parent.mkdir(parents=True, exist_ok=True)
        args.summary.write_text(expected, encoding="utf-8")
        return 0
    except (OSError, ValueError) as error:
        print(f"client_ledger.py: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
