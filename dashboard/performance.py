from datetime import date, datetime

from openpyxl import load_workbook


MONTHLY_HEADERS = ("Service By", "# of Clients", "BCBA", "RBT", "Total")
WEEKLY_HEADERS = ("Week Range", "# of Clients", "RBT", "BCBA")


def _number(value, field, row_number):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} in row {row_number} must be a number.")
    return float(value)


def _records(sheet, required_headers):
    headers = [cell.value for cell in sheet[1]]
    missing = [header for header in required_headers if header not in headers]
    if missing:
        raise ValueError(
            f"The '{sheet.title}' sheet is missing: {', '.join(missing)}."
        )
    positions = {header: headers.index(header) for header in headers if header is not None}
    return headers, positions


def read_performance_workbook(file_obj):
    """Validate the daily template and return dashboard-ready performance data."""
    workbook = load_workbook(file_obj, read_only=True, data_only=True)
    required_sheets = {"MoM Performance", "Weekly Performance"}
    missing_sheets = required_sheets - set(workbook.sheetnames)
    if missing_sheets:
        raise ValueError(
            "The upload must include the sheets: MoM Performance and Weekly Performance."
        )

    monthly_sheet = workbook["MoM Performance"]
    _headers, positions = _records(monthly_sheet, MONTHLY_HEADERS)
    monthly = []
    for row_number, row in enumerate(monthly_sheet.iter_rows(min_row=2, values_only=True), start=2):
        service_by = row[positions["Service By"]]
        if service_by is None:
            continue
        if not isinstance(service_by, (date, datetime)):
            raise ValueError(f"Service By in row {row_number} must be a date.")
        clients = _number(row[positions["# of Clients"]], "# of Clients", row_number)
        total = _number(row[positions["Total"]], "Total", row_number)
        monthly.append({
            "label": service_by.strftime("%b %Y"),
            "clients": clients,
            "bcba": _number(row[positions["BCBA"]], "BCBA", row_number),
            "rbt": _number(row[positions["RBT"]], "RBT", row_number),
            "total": total,
            "hours_per_client": round(total / clients, 2) if clients else 0,
        })
    if not monthly:
        raise ValueError("The MoM Performance sheet does not contain any performance rows.")

    weekly_sheet = workbook["Weekly Performance"]
    headers, positions = _records(weekly_sheet, WEEKLY_HEADERS)
    weekly = []
    for row_number, row in enumerate(weekly_sheet.iter_rows(min_row=2, values_only=True), start=2):
        label = row[positions["Week Range"]]
        if not label:
            continue
        required_values = [row[positions[header]] for header in WEEKLY_HEADERS[1:]]
        if all(value is None for value in required_values):
            continue
        weekly.append({
            "label": str(label),
            "clients": _number(row[positions["# of Clients"]], "# of Clients", row_number),
            "rbt": _number(row[positions["RBT"]], "RBT", row_number),
            "bcba": _number(row[positions["BCBA"]], "BCBA", row_number),
        })
    if not weekly:
        raise ValueError("The Weekly Performance sheet does not contain any performance rows.")
    return {"monthly": monthly, "weekly": weekly}


def performance_context(performance_data):
    if not performance_data:
        return {"has_performance_data": False}
    monthly = performance_data["monthly"]
    weekly = performance_data["weekly"]
    latest = monthly[-1]
    return {
        "has_performance_data": True,
        "latest_total_hours": round(latest["total"], 2),
        "latest_client_count": int(latest["clients"]),
        "latest_hours_per_client": latest["hours_per_client"],
        "monthly_labels": [item["label"] for item in monthly],
        "monthly_total_values": [item["total"] for item in monthly],
        "hours_per_client_values": [item["hours_per_client"] for item in monthly],
        "weekly_labels": [item["label"] for item in weekly],
        "weekly_rbt_values": [item["rbt"] for item in weekly],
        "weekly_bcba_values": [item["bcba"] for item in weekly],
        "tracker_months": monthly[-6:],
        "tracker_weeks": weekly[-6:],
    }
