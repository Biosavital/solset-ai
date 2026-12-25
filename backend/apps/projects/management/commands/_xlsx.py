from openpyxl import load_workbook


def read_rows(path):
    """Yield each data row as a dict keyed by header names (header row = 1)."""
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    it = ws.iter_rows(values_only=True)
    try:
        headers = [str(h).strip() if h is not None else "" for h in next(it)]
    except StopIteration:
        return
    for row in it:
        if all(v is None for v in row):
            continue
        yield dict(zip(headers, row))
    wb.close()