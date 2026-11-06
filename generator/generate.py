"""Write the 20-sheet LIFELINE workbook from a group seed."""

import argparse
import re
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from generator.world import make_world
from schema import HEADERS


def generate(seed, output):
    workbook = Workbook(write_only=True)
    epoch = datetime(2000, 1, 1, tzinfo=timezone.utc)
    workbook.properties.creator = "LIFELINE"
    workbook.properties.created = epoch
    workbook.properties.modified = epoch
    sheets = {}
    for name, header in HEADERS.items():
        sheet = workbook.create_sheet(name)
        sheet.freeze_panes = "B2"
        for index, field in enumerate(header, 1):
            width = 55 if field in {"text", "report_a", "report_b", "pattern"} else max(12, len(field) + 3)
            sheet.column_dimensions[get_column_letter(index)].width = width
        labels = []
        for field in header:
            cell = WriteOnlyCell(sheet, value=field)
            cell.fill = PatternFill("solid", fgColor="1F3348")
            cell.font = Font(color="FFFFFF", bold=True)
            cell.alignment = Alignment(vertical="center")
            labels.append(cell)
        sheet.append(labels)
        sheets[name] = sheet

    for case in make_world(seed):
        for name, rows in case.items():
            for row in rows:
                sheets[name].append(row)

    # Stable metadata makes repeated builds byte-identical on the pinned dependency.
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        temp_xlsx = Path(tmp) / "raw.xlsx"
        stable_xlsx = Path(tmp) / "stable.xlsx"
        workbook.save(temp_xlsx)
        with ZipFile(temp_xlsx) as source, ZipFile(stable_xlsx, "w") as destination:
            for name in source.namelist():
                contents = source.read(name)
                if name == "docProps/core.xml":
                    contents = re.sub(rb"(<dcterms:modified[^>]*>)[^<]+",
                                      rb"\g<1>2000-01-01T00:00:00Z", contents)
                entry = ZipInfo(name, date_time=(2000, 1, 1, 0, 0, 0))
                destination.writestr(entry, contents, compress_type=ZIP_DEFLATED)
        stable_xlsx.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=Path("cases.xlsx"))
    args = parser.parse_args()
    if args.seed < 0:
        parser.error("--seed must be a nonnegative integer")
    generate(args.seed, args.output)
    print(f"Wrote 50 cases to {args.output}")


if __name__ == "__main__":
    main()
