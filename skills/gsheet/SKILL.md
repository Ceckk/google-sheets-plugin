---
name: gsheet
description: Use when the user asks to read, write, update, or manage Google Sheets data. Also triggers for spreadsheet operations, CSV exports, tabular data in Google Drive, or creating charts/graphs in sheets.
argument-hint: <command> [args] — list, read, write, append, clear, info, create
allowed-tools: [Bash, Read]
---

# /gsheet — Google Sheets Integration

Read, write, format, and chart Google Sheets using the gcloud CLI. No MCP server needed.

## Prerequisites

The user must have:
1. `gcloud` CLI installed (`brew install google-cloud-sdk`)
2. Authenticated: `gcloud auth login --enable-gdrive-access`
3. Sheets API enabled: `gcloud services enable sheets.googleapis.com`

If any of these fail, guide the user through setup.

## Script Location

The main script is at the path relative to this plugin:
```
scripts/google-sheets.py
```

Resolve the absolute path using this SKILL.md's location:
```bash
SCRIPT_DIR="$(dirname "$(find ~/.claude -path "*/gsheet/scripts/google-sheets.py" 2>/dev/null | head -1)")"
SCRIPT="$SCRIPT_DIR/google-sheets.py"
```

Or if the plugin is installed at a known path, the script is in `skills/gsheet/scripts/google-sheets.py` relative to the plugin root.

Ensure gcloud is on PATH:
```bash
export PATH="/opt/homebrew/share/google-cloud-sdk/bin:$PATH"
```

## Command Routing

Parse `$ARGUMENTS`:

- **`list [query]`** → List recent spreadsheets, optionally filtered by name
- **`read SHEET_ID "Range"`** → Read cell values from a range
- **`write SHEET_ID "Range" '[[values]]'`** → Write values to cells
- **`append SHEET_ID "SheetName" '[[values]]'`** → Append rows
- **`clear SHEET_ID "Range"`** → Clear cell values
- **`info SHEET_ID`** → Show spreadsheet metadata (title, sheets, sizes)
- **`create "Title"`** → Create a new spreadsheet
- **No arguments / natural language** → Infer the operation from context

## Basic Operations

### List spreadsheets
```bash
python3 "$SCRIPT" list
python3 "$SCRIPT" list "budget"
```

### Read data
```bash
python3 "$SCRIPT" read SPREADSHEET_ID 'Sheet1!A1:D10'
python3 "$SCRIPT" read SPREADSHEET_ID 'Sheet1!A1:D10' --json
```

### Write data
```bash
python3 "$SCRIPT" write SPREADSHEET_ID 'Sheet1!A1' '[["Name","Score"],["Alice",95]]'
```

### Append rows
```bash
python3 "$SCRIPT" append SPREADSHEET_ID 'Sheet1' '[["New","Data","Here"]]'
```

### Create spreadsheet
```bash
python3 "$SCRIPT" create "My New Sheet"
```

### Get info
```bash
python3 "$SCRIPT" info SPREADSHEET_ID
```

## Advanced Operations (via Sheets API batchUpdate)

For formatting, charts, data validation, and sheet management, use `curl` with gcloud auth:

```bash
TOKEN=$(gcloud auth print-access-token)
curl -s -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  "https://sheets.googleapis.com/v4/spreadsheets/SHEET_ID:batchUpdate" \
  -d '{"requests": [...]}'
```

### Formatting cells
```json
{"repeatCell": {
  "range": {"sheetId": 0, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": 5},
  "cell": {"userEnteredFormat": {
    "backgroundColor": {"red": 0.2, "green": 0.2, "blue": 0.4},
    "textFormat": {"bold": true, "foregroundColor": {"red": 1, "green": 1, "blue": 1}}
  }},
  "fields": "userEnteredFormat(backgroundColor,textFormat)"
}}
```

### Adding a chart
```json
{"addChart": {
  "chart": {
    "position": {"overlayPosition": {
      "anchorCell": {"sheetId": 0, "rowIndex": 0, "columnIndex": 7},
      "widthPixels": 600, "heightPixels": 400
    }},
    "spec": {
      "title": "Chart Title",
      "basicChart": {
        "chartType": "LINE",
        "domains": [{"domain": {"sourceRange": {"sources": [{"sheetId": 0, "startRowIndex": 0, "endRowIndex": 13, "startColumnIndex": 0, "endColumnIndex": 1}]}}}],
        "series": [{"series": {"sourceRange": {"sources": [{"sheetId": 0, "startRowIndex": 0, "endRowIndex": 13, "startColumnIndex": 1, "endColumnIndex": 2}]}}, "targetAxis": "LEFT_AXIS"}],
        "headerCount": 1
      }
    }
  }
}}
```

### Data validation (dropdown)
```json
{"setDataValidation": {
  "range": {"sheetId": 0, "startRowIndex": 1, "endRowIndex": 50, "startColumnIndex": 2, "endColumnIndex": 3},
  "rule": {
    "condition": {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": "Active"}, {"userEnteredValue": "Inactive"}]},
    "showCustomUi": true
  }
}}
```

### Conditional formatting
```json
{"addConditionalFormatRule": {
  "rule": {
    "ranges": [{"sheetId": 0, "startRowIndex": 1, "endRowIndex": 13, "startColumnIndex": 3, "endColumnIndex": 4}],
    "booleanRule": {
      "condition": {"type": "NUMBER_LESS", "values": [{"userEnteredValue": "0"}]},
      "format": {"textFormat": {"foregroundColor": {"red": 0.8, "green": 0.1, "blue": 0.1}}}
    }
  },
  "index": 0
}}
```

## Tips

- The SPREADSHEET_ID is the long string in the URL: `https://docs.google.com/spreadsheets/d/THIS_PART/edit`
- Use `valueInputOption=USER_ENTERED` for formulas (the script does this by default)
- Chart types: LINE, BAR, COLUMN, PIE, SCATTER, AREA, COMBO
- sheetId 0 = first sheet. Use `info` command to find sheet names, then use batchUpdate `getSheetByName` pattern
- Formulas work in write: `[["=SUM(A1:A10)"]]`
- Token refreshes automatically via gcloud

---

Command: $ARGUMENTS
