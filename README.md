# gdindex-download

A Python script for recursively downloading folders from sites built on
[`@googledrive/index`](https://www.npmjs.com/package/@googledrive/index) — a
Cloudflare Workers–based front end that presents a Google Drive as a public
file browser (URLs shaped like `https://host/0:/some/folder/`).

It was built against `https://drive.labhub.eu.org/0:/addons/qemu/`, a public
library of QEMU disk images for network-emulation labs (PNETLab/EVE-NG style
vendor images: Cisco, Fortinet, Juniper, pfSense, etc.), but it works against
any site running the same software.

## What it does

- Downloads a **curated list of specific subfolders** (not the whole drive)
  under a given base path, recursing into each one and pulling every file
  it finds.
- **Skips files over a size limit** (1 GB by default) so you don't
  accidentally pull down huge disk images.
- Retries automatically on transient server errors, with backoff.
- Resumes safely — if a file already exists locally, it's skipped rather
  than re-downloaded.
- Logs failures per-folder and keeps going instead of dying on one bad
  folder.

## How the site's API works (and why the script is built this way)

This isn't a generic web scraper — it talks to the site's actual JSON API,
which was reverse-engineered while building this tool:

1. **Listing a folder**: the frontend `POST`s to the *folder's own URL*
   (e.g. `POST https://host/0:/addons/qemu/some-folder/`) with an empty (or
   paginated) JSON body, and gets back JSON shaped like:
   ```json
   {
     "nextPageToken": "...",
     "data": { "files": [ { "name": "...", "mimeType": "...", "size": "...", "link": "/download.aspx?..." }, ... ] }
   }
   ```
   Folders are identified by `mimeType == "application/vnd.google-apps.folder"`.
   Everything else is a file.

2. **Downloading a file**: each file entry already includes a signed,
   time-limited `link` (a `/download.aspx?file=...&expiry=...&mac=...`
   URL) — no separate "get download URL" call is needed, just prepend
   the base URL and GET it.

3. **Pagination**: the API returns up to 100 items per call. Requesting
   more triggers a `nextPageToken`, which must be sent back on the next
   call to get the next page.

4. **Why the script avoids listing large parent folders**: the site runs
   on a Cloudflare Worker with a CPU/memory budget. Listing a very large
   folder (or paging deep through one) reliably throws:
   ```
   Error 1102: Worker exceeded resource limits
   ```
   a hard `503` from Cloudflare — not something a client can retry its way
   around indefinitely, and in testing, deep pagination on large folders
   returned far more items than the folder visibly contained (thousands,
   vs. the ~330 shown in the browser), suggesting the underlying listing
   isn't cleanly scoped once you paginate deep into it. **The fix was to
   never list the big parent folder at all** — instead, the script goes
   straight to each wanted subfolder's own URL (which is small and cheap
   to list, exactly like clicking into it in a browser) and recurses from
   there.

## Requirements

```bash
pip install requests
```

## Usage

Edit the `SELECTED_FOLDERS` list near the top of the script — it's a plain
Python list of exact folder names (case-sensitive, copied from the site's
listing), grouped by category with comments. Add or remove entries as you
like.

**Dry run** (prints the planned folder paths, makes no network calls):

```bash
python3 gdindex_download.py --path addons/qemu --list-only
```

**Real run:**

```bash
python3 gdindex_download.py --path addons/qemu --out ./qemu_download --delay 2
```

**Download everything** under a path instead of just `SELECTED_FOLDERS`:

```bash
python3 gdindex_download.py --path addons/qemu --out ./qemu_download --all
```

### Options

| Flag | Default | What it does |
|---|---|---|
| `--base-url` | `https://drive.labhub.eu.org` | Site root |
| `--drive` | `0` | Drive index prefix (the number before `:` in the URL) |
| `--path` | `addons/qemu` | Base path that `SELECTED_FOLDERS` entries are relative to |
| `--out` | `./qemu_download` | Local output directory |
| `--password` | *(none)* | Folder password, if the site requires one |
| `--delay` | `1.0` | Seconds to pause between folders (keeps the Worker happy) |
| `--page-size` | *(unset)* | Requested items per page (server appears to cap at 100 regardless) |
| `--page-delay` | `3.0` | Seconds to pause between pagination pages within one folder |
| `--max-size-gb` | `1.0` | Skip files larger than this. `0` or negative disables the filter |
| `--list-only` | off | Print the plan and exit — no downloads |
| `--all` | off | Ignore `SELECTED_FOLDERS`, recurse everything under `--path` |

## Known limitations

- `SELECTED_FOLDERS` is a hand-curated snapshot of one folder's contents at
  the time this was built — the site's structure can change.
- The 1 GB size filter relies on the server reporting a `size` field per
  file; if it's missing, the file downloads regardless (fail-open, not
  fail-closed).
- No authentication beyond an optional folder password — this only works
  for publicly listable content.
