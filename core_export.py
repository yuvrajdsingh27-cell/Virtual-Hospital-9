"""Proper Excel (.xlsx) export: a styled sheet with a branded header row and auto-sized columns."""
from __future__ import annotations

import io

import pandas as pd

import core_config as config

_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def to_xlsx(df: pd.DataFrame, sheet_name: str = "Sheet1", title: str | None = None) -> bytes:
    """Return formatted .xlsx bytes for a DataFrame: bold white-on-teal headers, frozen header, tidy widths."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = (sheet_name or "Sheet1")[:31]

    start = 1
    if title:
        ws.cell(row=1, column=1, value=title).font = Font(bold=True, size=13, color="0F766E")
        start = 3

    head_fill = PatternFill("solid", fgColor="0D9488")
    head_font = Font(bold=True, color="FFFFFF")
    for c, col in enumerate(df.columns, start=1):
        cell = ws.cell(row=start, column=c, value=str(col))
        cell.fill, cell.font = head_fill, head_font
        cell.alignment = Alignment(horizontal="left", vertical="center")

    for r, (_, row) in enumerate(df.iterrows(), start=start + 1):
        for c, col in enumerate(df.columns, start=1):
            val = row[col]
            if pd.isna(val):
                val = ""
            elif hasattr(val, "item"):
                val = val.item()
            if not isinstance(val, (int, float, str, bool)):
                val = str(val)
            ws.cell(row=r, column=c, value=val)

    ws.freeze_panes = ws.cell(row=start + 1, column=1)
    for c, col in enumerate(df.columns, start=1):
        width = max(len(str(col)), *(len(str(v)) for v in df[col].astype(str))) if len(df) else len(str(col))
        ws.column_dimensions[get_column_letter(c)].width = min(max(width + 2, 10), 48)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def download_pair(st_module, df: pd.DataFrame, base_name: str, title: str | None = None, key: str | None = None) -> None:
    """Render Excel + CSV download buttons side by side."""
    c1, c2 = st_module.columns(2)
    c1.download_button("Export Excel", to_xlsx(df, base_name.replace("_", " ").title(), title or config.APP_NAME),
                       f"{base_name}.xlsx", _MIME, icon=":material/download:", width="stretch",
                       key=f"xlsx_{key or base_name}")
    c2.download_button("Export CSV", df.to_csv(index=False).encode(), f"{base_name}.csv", "text/csv",
                       icon=":material/download:", width="stretch", key=f"csv_{key or base_name}")
