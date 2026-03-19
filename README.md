# Google Sheets Plugin for Claude Code

Read, write, format, and chart Google Sheets directly from Claude Code. No MCP server needed — uses `gcloud` CLI for authentication.

## Setup (5 minutes)

### 1. Install gcloud CLI

```bash
brew install google-cloud-sdk
```

### 2. Authenticate

```bash
gcloud auth login --enable-gdrive-access
```

This opens your browser — log in with your Google account. Any spreadsheet you can see in Google Drive becomes accessible.

### 3. Enable the Sheets API

```bash
gcloud services enable sheets.googleapis.com
```

If you don't have a Google Cloud project yet:
```bash
gcloud projects create my-sheets-project
gcloud config set project my-sheets-project
gcloud services enable sheets.googleapis.com
```

### 4. Install the plugin

```bash
claude plugin add /path/to/google-sheets-plugin
```

Or clone and add:
```bash
git clone https://github.com/YOUR_USER/google-sheets-plugin.git
claude plugin add ./google-sheets-plugin
```

## Usage

### Natural language (just ask Claude)

```
Read the sales data from my Q1 Report spreadsheet
Add a row to my budget sheet: March, 5000, 3200
Create a chart showing revenue trends in my analytics sheet
```

### Slash command

```
/gsheet list                                    — list your recent spreadsheets
/gsheet list "budget"                           — search by name
/gsheet read SHEET_ID "Sheet1!A1:D10"           — read a range
/gsheet write SHEET_ID "Sheet1!A1" [["a",1]]    — write cells
/gsheet append SHEET_ID "Sheet1" [["new row"]]  — append rows
/gsheet clear SHEET_ID "Sheet1!A2:D100"         — clear a range
/gsheet info SHEET_ID                           — show sheet metadata
/gsheet create "My New Sheet"                   — create a spreadsheet
```

The `SHEET_ID` is the long string in your spreadsheet URL:
```
https://docs.google.com/spreadsheets/d/THIS_PART_HERE/edit
```

## What it can do

| Feature | How |
|---------|-----|
| **Read cells** | Any range in A1 notation |
| **Write cells** | Single cells or bulk ranges |
| **Append rows** | Add data to the end of a sheet |
| **Formulas** | SUM, AVERAGE, VLOOKUP, INDEX/MATCH, SUMIF, etc. |
| **Create spreadsheets** | Brand new sheets in your Drive |
| **List spreadsheets** | Search your Drive by name |
| **Format cells** | Bold, colors, borders, number formats (via Sheets API) |
| **Conditional formatting** | Color rules based on values |
| **Charts** | Line, bar, pie, and more (via Sheets API) |
| **Data validation** | Dropdowns, number ranges |
| **Multiple sheets** | Create/manage tabs within a spreadsheet |
| **Freeze rows/cols** | Keep headers visible |

## How it works

- Uses `gcloud auth print-access-token` for authentication (auto-refreshes)
- Calls the Google Sheets API v4 directly — no intermediary services
- All data stays between you and Google — no third parties
- Free tier: 300 requests/minute (Google Sheets API quota)
- Re-authenticate occasionally with `gcloud auth login --enable-gdrive-access`

## Requirements

- macOS / Linux (gcloud CLI via brew or apt)
- Google account (free)
- Google Cloud project (free tier, no billing required for Sheets API)
- Python 3.8+ (stdlib only, no pip packages needed)

## Troubleshooting

**"gcloud: command not found"**
→ Run `brew install google-cloud-sdk` and restart your terminal

**"Request had insufficient authentication scopes"**
→ Re-authenticate: `gcloud auth login --enable-gdrive-access`

**"Google Sheets API has not been enabled"**
→ Run: `gcloud services enable sheets.googleapis.com`

**"The caller does not have permission"**
→ Make sure you're accessing a spreadsheet owned by or shared with your Google account

## License

MIT
