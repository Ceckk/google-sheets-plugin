#!/usr/bin/env python3
"""Read, write, and manage Google Sheets via gcloud auth.

Requires: gcloud CLI installed and authenticated (`gcloud auth login --enable-gdrive-access`)

Usage:
    python3 google-sheets.py read SPREADSHEET_ID "Sheet1!A1:D10"
    python3 google-sheets.py read SPREADSHEET_ID "Sheet1!A1:D10" --json
    python3 google-sheets.py write SPREADSHEET_ID "Sheet1!A1" '[["Name","Score"],["Alice",95]]'
    python3 google-sheets.py append SPREADSHEET_ID "Sheet1" '[["Bob",88,"2026-03-19"]]'
    python3 google-sheets.py clear SPREADSHEET_ID "Sheet1!A2:D100"
    python3 google-sheets.py info SPREADSHEET_ID
    python3 google-sheets.py list                          # list recent spreadsheets from Drive
    python3 google-sheets.py create "My New Sheet"         # create a new spreadsheet

The SPREADSHEET_ID is the long string in the URL:
    https://docs.google.com/spreadsheets/d/THIS_PART/edit

Stdlib only — no external dependencies.
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.request
import urllib.error
import urllib.parse

GCLOUD_PATH = None
for p in [
    "/opt/homebrew/share/google-cloud-sdk/bin/gcloud",
    "/usr/local/share/google-cloud-sdk/bin/gcloud",
    "/usr/bin/gcloud",
    "/opt/homebrew/bin/gcloud",
]:
    if os.path.isfile(p):
        GCLOUD_PATH = p
        break

SHEETS_API = "https://sheets.googleapis.com/v4/spreadsheets"
DRIVE_API = "https://www.googleapis.com/drive/v3/files"


def get_token():
    """Get OAuth token from gcloud CLI."""
    cmd = GCLOUD_PATH or "gcloud"
    try:
        result = subprocess.run(
            [cmd, "auth", "print-access-token"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode != 0:
            print(f"Error: gcloud auth failed. Run: gcloud auth login --enable-gdrive-access", file=sys.stderr)
            sys.exit(1)
        return result.stdout.strip()
    except FileNotFoundError:
        print("Error: gcloud CLI not found. Install: brew install google-cloud-sdk", file=sys.stderr)
        sys.exit(1)


def api_request(url, method="GET", data=None, token=None):
    """Make an authenticated request to Google API."""
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        error_body = e.read().decode()
        try:
            err = json.loads(error_body)
            msg = err.get("error", {}).get("message", error_body)
        except json.JSONDecodeError:
            msg = error_body
        print(f"Error {e.code}: {msg}", file=sys.stderr)
        sys.exit(1)


def cmd_read(args):
    """Read values from a range."""
    token = get_token()
    range_encoded = urllib.parse.quote(args.range, safe="!:")
    url = f"{SHEETS_API}/{args.spreadsheet_id}/values/{range_encoded}"
    result = api_request(url, token=token)
    values = result.get("values", [])
    if args.json:
        print(json.dumps(values, indent=2))
    else:
        if not values:
            print("(empty)")
            return
        # Calculate column widths for pretty printing
        widths = [0] * max(len(row) for row in values)
        for row in values:
            for i, cell in enumerate(row):
                widths[i] = max(widths[i], len(str(cell)))
        for row in values:
            cells = [str(cell).ljust(widths[i]) for i, cell in enumerate(row)]
            print("  ".join(cells))


def cmd_write(args):
    """Write values to a range."""
    token = get_token()
    try:
        values = json.loads(args.values)
    except json.JSONDecodeError:
        print("Error: values must be valid JSON array, e.g. '[[\"a\",1],[\"b\",2]]'", file=sys.stderr)
        sys.exit(1)
    range_encoded = urllib.parse.quote(args.range, safe="!:")
    url = f"{SHEETS_API}/{args.spreadsheet_id}/values/{range_encoded}?valueInputOption=USER_ENTERED"
    data = {"values": values}
    result = api_request(url, method="PUT", data=data, token=token)
    updated = result.get("updatedCells", 0)
    print(f"Updated {updated} cells in {result.get('updatedRange', args.range)}")


def cmd_append(args):
    """Append rows to a sheet."""
    token = get_token()
    try:
        values = json.loads(args.values)
    except json.JSONDecodeError:
        print("Error: values must be valid JSON array, e.g. '[[\"a\",1],[\"b\",2]]'", file=sys.stderr)
        sys.exit(1)
    range_encoded = urllib.parse.quote(args.sheet, safe="!:")
    url = f"{SHEETS_API}/{args.spreadsheet_id}/values/{range_encoded}:append?valueInputOption=USER_ENTERED&insertDataOption=INSERT_ROWS"
    data = {"values": values}
    result = api_request(url, method="POST", data=data, token=token)
    updates = result.get("updates", {})
    print(f"Appended {updates.get('updatedRows', 0)} rows to {updates.get('updatedRange', args.sheet)}")


def cmd_clear(args):
    """Clear values from a range."""
    token = get_token()
    range_encoded = urllib.parse.quote(args.range, safe="!:")
    url = f"{SHEETS_API}/{args.spreadsheet_id}/values/{range_encoded}:clear"
    result = api_request(url, method="POST", data={}, token=token)
    print(f"Cleared {result.get('clearedRange', args.range)}")


def cmd_info(args):
    """Get spreadsheet metadata."""
    token = get_token()
    url = f"{SHEETS_API}/{args.spreadsheet_id}?fields=properties,sheets.properties"
    result = api_request(url, token=token)
    props = result.get("properties", {})
    print(f"Title: {props.get('title', '?')}")
    print(f"Locale: {props.get('locale', '?')}")
    print(f"Sheets:")
    for sheet in result.get("sheets", []):
        sp = sheet.get("properties", {})
        grid = sp.get("gridProperties", {})
        print(f"  - {sp.get('title', '?')} ({grid.get('rowCount', '?')} rows x {grid.get('columnCount', '?')} cols)")


def cmd_list(args):
    """List recent spreadsheets from Google Drive."""
    token = get_token()
    query = "mimeType='application/vnd.google-apps.spreadsheet'"
    if args.query:
        query += f" and name contains '{args.query}'"
    params = urllib.parse.urlencode({
        "q": query,
        "orderBy": "modifiedTime desc",
        "pageSize": args.limit,
        "fields": "files(id,name,modifiedTime,webViewLink)",
    })
    url = f"{DRIVE_API}?{params}"
    result = api_request(url, token=token)
    files = result.get("files", [])
    if not files:
        print("No spreadsheets found.")
        return
    for f in files:
        modified = f.get("modifiedTime", "")[:10]
        print(f"  {modified}  {f['id']}  {f['name']}")


def cmd_create(args):
    """Create a new spreadsheet."""
    token = get_token()
    data = {"properties": {"title": args.title}}
    result = api_request(SHEETS_API, method="POST", data=data, token=token)
    sid = result.get("spreadsheetId", "")
    url = result.get("spreadsheetUrl", "")
    print(f"Created: {args.title}")
    print(f"ID: {sid}")
    print(f"URL: {url}")


def main():
    parser = argparse.ArgumentParser(description="Google Sheets CLI via gcloud auth")
    sub = parser.add_subparsers(dest="command", required=True)

    # read
    p = sub.add_parser("read", help="Read values from a range")
    p.add_argument("spreadsheet_id", help="Spreadsheet ID from URL")
    p.add_argument("range", help="Range in A1 notation, e.g. Sheet1!A1:D10")
    p.add_argument("--json", action="store_true", help="Output as JSON")

    # write
    p = sub.add_parser("write", help="Write values to a range")
    p.add_argument("spreadsheet_id", help="Spreadsheet ID from URL")
    p.add_argument("range", help="Starting cell, e.g. Sheet1!A1")
    p.add_argument("values", help='JSON array, e.g. \'[["a",1],["b",2]]\'')

    # append
    p = sub.add_parser("append", help="Append rows to a sheet")
    p.add_argument("spreadsheet_id", help="Spreadsheet ID from URL")
    p.add_argument("sheet", help="Sheet name, e.g. Sheet1")
    p.add_argument("values", help='JSON array of rows, e.g. \'[["a",1]]\'')

    # clear
    p = sub.add_parser("clear", help="Clear values from a range")
    p.add_argument("spreadsheet_id", help="Spreadsheet ID from URL")
    p.add_argument("range", help="Range to clear, e.g. Sheet1!A2:D100")

    # info
    p = sub.add_parser("info", help="Get spreadsheet metadata")
    p.add_argument("spreadsheet_id", help="Spreadsheet ID from URL")

    # list
    p = sub.add_parser("list", help="List recent spreadsheets from Drive")
    p.add_argument("query", nargs="?", help="Optional search term")
    p.add_argument("--limit", type=int, default=10, help="Max results")

    # create
    p = sub.add_parser("create", help="Create a new spreadsheet")
    p.add_argument("title", help="Spreadsheet title")

    args = parser.parse_args()
    commands = {
        "read": cmd_read, "write": cmd_write, "append": cmd_append,
        "clear": cmd_clear, "info": cmd_info, "list": cmd_list, "create": cmd_create,
    }
    # Fix zsh backslash-escaping of ! in range arguments
    for attr in ("range", "sheet"):
        if hasattr(args, attr):
            setattr(args, attr, getattr(args, attr).replace("\\!", "!"))
    commands[args.command](args)


if __name__ == "__main__":
    main()
