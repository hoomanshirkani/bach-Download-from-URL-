#!/usr/bin/env python3
"""
Recursively download a folder (and all subfolders) from a site running
@googledrive/index (Cloudflare-Workers Google Drive front-end), such as:
    https://drive.labhub.eu.org/0:/addons/qemu/

Usage:
    pip install requests
    python3 gdindex_download.py --base-url https://drive.labhub.eu.org \
        --drive 0 --path addons/qemu --out ./qemu_download
"""

import argparse
import os
import sys
import time

try:
    import requests
except ImportError:
    sys.exit("Missing dependency. Install it with:\n  pip install requests")

FOLDER_MIME = "application/vnd.google-apps.folder"

# ---------------------------------------------------------------------------
# Curated selection of top-level folders inside addons/qemu to download.
# Edit this list freely — add/remove exact folder names (must match the
# listing exactly, case-sensitive). Grouped by category for readability.
# ---------------------------------------------------------------------------
SELECTED_FOLDERS = [
    # --- Cisco ---
    "Cisco ACS", "acs-5.6",
    "Cisco ASA", "asa-8.02", "asa-8.42", "asa-915-16-k8-CL-L",
    "Cisco ASAv", "asav-9-18-2", "asav-9-20-2", "asav-9.19.1-PLR-Licensed",
    "asav-941-200", "asav-953-9", "asav-962-001", "asav-963-1", "asav-971-001",
    "asav-981", "asav-992-59",
    "Cisco Catalyst 8000V Edge", "cat8000v-17-09-01a", "cat8000v-17-13-01a",
    "Cisco Catalyst 9000v", "cat9000v-17-10-01prd7", "cat9000v-q200-17-12-01prd9",
    "cat9000v-uadp-17-12-01prd9", "cat9kv-17-10-01prd7",
    "Cisco CML2 Alpine", "Cisco CML2 tcl",
    "Cisco CSR1000v (SD-WAN)", "Cisco CSR1000v 16.x", "Cisco CSR1000v 17.x",
    "csr1000v-17-03-06", "csr1000v-17-03-08a", "csr1000v-9.03.13.01.S",
    "csr1000v-universalk9-15.4-3S", "csr1000v-universalk9.03.12.03.S.154-2.S3",
    "csr1000v-universalk9.03.16.00.S.155-3.S5", "csr1000v-universalk9.03.17.03.S.156-1.S3",
    "csr1000vng-universalk9.16.03.07.Denali", "csr1000vng-universalk9.16.04.01.Everest",
    "Cisco CUCM", "cucm-11.5.1",
    "Cisco DCNM",
    "Cisco ESA",
    "Cisco FirePOWER6", "Cisco FirePOWER7", "firepower-DEFC-5.4.0-763",
    "firepower6-FMC-6.2.0-362", "firepower6-FMC-6.3.0-83", "firepower6-FMC-6.6.0",
    "firepower6-FTD-6.2.0-362", "firepower6-FTD-6.3.0-83", "firepower6-FTD-6.6.0",
    "firepower6-FTD-6.7.0-65", "firepower6-NGIPS-6.2.0-362", "firepower6-NGIPS-6.3.0-83",
    "Cisco ISE", "ise-2.0", "ise-2.2.0.470.SPA", "ise-2.7.0.356.SPA", "ise-3.0.0.458.SPA",
    "Cisco ISRv", "Cisco ISRv (SD-WAN)",
    "iosv-159-3-m6", "iosv-159-3-m8", "iosvl2-2020",
    "vios-15.5.3M", "vios-adventerprisek9-m-15.4-1.3.0-181", "vios-adventerprisek9-m-15.6.2T",
    "vios-adventerprisek9-m.SPA.154-3M8", "vios-adventerprisek9-m.spa.159-3.m2",
    "vios-adventerprisek9-m.SPA.159-3.M3",
    "viosl2-15.2.4.55e", "viosl2-adventerprisek9-m-15.2.4055",
    "viosl2-adventerprisek9-m.ssa.high_iron_20190423", "viosl2-adventerpriseK9-M_152_May_2018",
    "Cisco ND (Nexus Dashboard)",
    "Cisco Nexus 5K Titanium", "Cisco Nexus 7K Titanium", "Cisco Nexus 9000v switch",
    "nxosv9300-10-3-1-f", "nxosv9300-10-4-2-f", "nxosv9k-7.0.3.I5.2", "nxosv9k-9.2.1", "nxosv9k-9.2.2",
    "Cisco Prime Infra", "prime-APL-3.3.0.0.342-1-K9",
    "Cisco SMA Zeus",
    "Cisco StealthWatch", "stealth-SMC-7.1.2",
    "Cisco TRex", "alpine-3-16-2-trex", "alpine-trex-3-19-1",
    "Cisco UCS Platform Emulator", "ucspe-3.1.2e",
    "Cisco vIOS",
    "Cisco Viptela SD-WAN", "vtbond-20.3.1", "vtbond-iptela-vcontainer-19.1.0",
    "vtedge-viptela-edge-19.1.0", "vtmanage-iptela-vmanage-19.1.0", "vtmgmt-20.3.1",
    "vtsmart-20.3.1", "vtsmart-viptela-smart-19.1.0",
    "Cisco vWAAS", "vwaas-200-5.5.3",
    "Cisco vWLC", "vwlc-8.1.111", "vwlc-8.3.141",
    "Cisco Wireless C9800-CL",
    "Cisco WSA",
    "Cisco XRv", "Cisco XRv9000", "xrv-k9-5.2.2", "xrv-k9-6.0.1", "xrv-k9-6.1.3",
    "xrv9k-fullk9-6.4.1", "xrv9k-fullk9-6.5.1", "iosxrv9000-7-11-1", "iosxrv9000-7-7-1",
    "CCIE Enterprise Infrastructure - Host VM", "ccie-host-vm",
    "cda-1.0.0.011",
    "cips-7.1-11E4-S926", "cips-ips7",
    "vIPS-7.0.8",
    "vnam-6-2-1",

    # --- Fortinet ---
    "Fortinet", "fortinet-5.2", "fortinet-FAZ-6-4-build2002", "fortinet-FAZ-v5.4-build0753",
    "fortinet-FGT-v6-4-build1579", "fortinet-FGT-v6.0-build163", "fortinet-FGT-v6.2.3",
    "fortinet-FGT-V6.46-build1879", "fortinet-FGT-v7.0.3build0237", "fortinet-FMG-v5.4-build1151",
    "fortinet-FMG-v6-4-build2002", "fortinet-FMG-v6.2.3-build1235", "fortinet-mail-v53-build0593",

    # --- Zabbix ---
    "Zabbix", "zabbix-3.0", "Zabbix3.4",

    # --- pfSense ---
    "pfSense FW", "pfSense Plus", "pfsense-2.3.3", "pfsense-CE-2.5.2", "pfsense-CE-2.6",

    # --- VMware ---
    "esxi-5.5", "esxi-6.0", "esxi-6.5", "esxi-7.0u1", "VMWare ESXi", "VMWare NSX-T",
    "VMWare vCenter", "VMWare Velocloud SD-WAN", "nsx-6.4.6-14819921",

    # --- Mikrotik ---
    "Mikrotik Cloud router", "mikrotik-6.39", "mikrotik-6.42.9", "mikrotik-6.49",

    # --- Kali ---
    "kali",

    # --- "Security tools" (best-guess: firewalls/UTM/security appliances     ---
    # --- not already covered above — REVIEW AND TRIM THIS SECTION YOURSELF) ---
    "Alienvault Cybersecurity OSSIM", "Barracuda", "barracuda-CC-mgmnt-NG-VC610",
    "barracuda-NGFW", "Check Point", "cpsg-R77-20 (checkpoint)", "cpsg-R80-20M1_T14",
    "cpsg-R81.10", "cpsg2-R81.20-Licensed", "cpsms-R81.20-Licensed", "Clavister Netwall cOS",
    "cyberoam-FW", "DELL sonicwall", "sonicwall-11.3.0-319", "sonicwall-SNv270",
    "SonicWALL FW", "Sonic Switch", "Forescout CounterACT FW", "Hillstone",
    "Juniper vSRX-NG", "Juniper vSRX3.0", "vsrx-12.1X47-D20.7-domestic", "vsrxng-18.1R1.9",
    "Kerio Control FW", "kerio-control-9.3.2", "Netgate TNSR", "OPNsense", "Palo Alto",
    "Pulse Secure", "Radware Alteon", "radware-30.5.0.0", "alteon-va-30.5.0.0",
    "Sophos FW", "Sophos UTM", "WatchGuard FireboxV", "Plixer Scrutinizer",
    "Pi-hole(DNS)", "JumpServer", "F5 BIGIP", "bigip-11.6.0", "bigip12-1.2",
]


def build_list_url(base_url, drive_index, path):
    path = path.strip("/")
    base = base_url.rstrip("/")
    if path:
        return f"{base}/{drive_index}:/{path}/"
    return f"{base}/{drive_index}:/"


def warm_up_session(base_url, drive_index, session):
    """Load the site's HTML page first so it can set its auth/session cookie,
    exactly like a real browser would before the frontend JS starts POSTing."""
    url = build_list_url(base_url, drive_index, "")
    try:
        r = session.get(url, timeout=30, headers={"Accept": "text/html,*/*"})
        print(f"  warm-up GET {url} -> {r.status_code}, cookies: {list(session.cookies.keys())}")
    except Exception as e:
        print(f"  warm-up GET failed (continuing anyway): {e}")


def list_folder(base_url, drive_index, path, session, password="", max_retries=5, page_size=None, inter_page_delay=3.0):
    """POST to the folder's own URL to get its listing. Handles pagination
    and retries on transient Cloudflare Worker errors (503/1102, etc.)."""
    url = build_list_url(base_url, drive_index, path)
    all_files = []
    page_token = None
    page_num = 0
    while True:
        page_num += 1
        body = {}
        if page_token:
            body["pageToken"] = page_token
        if password:
            body["password"] = password
        if page_size:
            body["pageSize"] = page_size

        for attempt in range(1, max_retries + 1):
            r = session.post(
                url,
                json=body,
                timeout=30,
                headers={
                    "Accept": "application/json",
                    "Referer": url,
                    "Origin": base_url.rstrip("/"),
                    "X-Requested-With": "XMLHttpRequest",
                },
            )
            if r.ok:
                break
            print(f"  page {page_num}: HTTP {r.status_code} (attempt {attempt}/{max_retries})")
            print(f"  response body (first 300 chars): {r.text[:300]!r}")
            if r.status_code in (503, 502, 429) and attempt < max_retries:
                wait = min(45, 5 * attempt)
                print(f"  transient error, retrying in {wait}s...")
                time.sleep(wait)
                continue
            r.raise_for_status()
        else:
            raise RuntimeError(f"Giving up on {url} after {max_retries} attempts")

        data = r.json()
        files = (data.get("data") or {}).get("files", [])
        all_files.extend(files)
        page_token = data.get("nextPageToken")
        print(f"  page {page_num}: got {len(files)} items, {len(all_files)} total so far"
              f"{', more pages remain' if page_token else ', last page'}")
        if not page_token:
            break
        time.sleep(inter_page_delay)  # pace out pagination requests to avoid overloading the Worker
    return all_files


def download_file(base_url, link, dest_path, session, chunk_size=1024 * 1024, retries=3):
    if os.path.exists(dest_path):
        print(f"  skip (exists): {dest_path}")
        return
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    url = link if link.startswith("http") else base_url.rstrip("/") + link
    for attempt in range(1, retries + 1):
        try:
            print(f"  downloading: {dest_path}")
            with session.get(url, stream=True, timeout=60) as r:
                r.raise_for_status()
                tmp_path = dest_path + ".part"
                with open(tmp_path, "wb") as f:
                    for chunk in r.iter_content(chunk_size=chunk_size):
                        if chunk:
                            f.write(chunk)
                os.rename(tmp_path, dest_path)
            return
        except Exception as e:
            print(f"  attempt {attempt}/{retries} failed: {e}")
            time.sleep(2)
    print(f"  FAILED: {dest_path}")


def walk_and_download(base_url, drive_index, remote_path, local_root, session, password="", delay=1.0, page_size=None, page_delay=3.0, max_size_bytes=None):
    print(f"[dir] {remote_path or '/'}")
    entries = list_folder(base_url, drive_index, remote_path, session, password, page_size=page_size, inter_page_delay=page_delay)
    time.sleep(delay)  # be gentle on the Worker to avoid re-hitting resource limits
    for entry in entries:
        name = entry["name"]
        remote_child = (remote_path.rstrip("/") + "/" + name) if remote_path else name
        local_child = os.path.join(local_root, name)

        if entry.get("mimeType") == FOLDER_MIME:
            try:
                walk_and_download(base_url, drive_index, remote_child, local_child, session, password, delay, page_size, page_delay, max_size_bytes)
            except Exception as e:
                print(f"  FAILED subfolder '{remote_child}': {e}")
        else:
            size_str = entry.get("size")
            if max_size_bytes is not None and size_str is not None:
                try:
                    size_bytes = int(size_str)
                except ValueError:
                    size_bytes = None
                if size_bytes is not None and size_bytes > max_size_bytes:
                    print(f"  skip (too large: {size_bytes / (1024**3):.2f} GB): {remote_child}")
                    continue
            link = entry.get("link")
            if not link:
                print(f"  WARNING: no download link for {remote_child}, skipping")
                continue
            download_file(base_url, link, local_child, session)


def main():
    parser = argparse.ArgumentParser(description="Recursively download selected folders from a @googledrive/index site.")
    parser.add_argument("--base-url", default="https://drive.labhub.eu.org",
                         help="Base URL, scheme + host only")
    parser.add_argument("--drive", default="0", help="Drive index prefix (the number before the colon in the URL)")
    parser.add_argument("--path", default="addons/qemu",
                         help="Base folder to scan for selected subfolders, e.g. 'addons/qemu'")
    parser.add_argument("--out", default="./qemu_download", help="Local output directory")
    parser.add_argument("--password", default="", help="Folder password, if any")
    parser.add_argument("--delay", type=float, default=1.0, help="Seconds to pause between folder listings")
    parser.add_argument("--page-size", type=int, default=None,
                         help="Request fewer items per listing call (e.g. 50) to reduce per-request server load — try this if you hit repeated 503/1102 Worker errors")
    parser.add_argument("--page-delay", type=float, default=3.0,
                         help="Seconds to pause between pagination pages within the same folder listing")
    parser.add_argument("--max-size-gb", type=float, default=1.0,
                         help="Skip files larger than this many GB (default 1.0). Use 0 or a negative number to disable the size filter and download everything.")
    parser.add_argument("--list-only", action="store_true",
                         help="Only show which selected folders were found/missing — don't download anything")
    parser.add_argument("--all", action="store_true",
                         help="Ignore SELECTED_FOLDERS and download everything under --path")
    args = parser.parse_args()

    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0",
        "Content-Type": "application/json",
    })

    print(f"Starting:\n  base_url = {args.base_url}\n  drive    = {args.drive}\n  path     = {args.path}\n  out      = {args.out}\n")
    warm_up_session(args.base_url, args.drive, session)

    max_size_bytes = int(args.max_size_gb * 1024**3) if args.max_size_gb and args.max_size_gb > 0 else None
    if max_size_bytes:
        print(f"Size filter: skipping files over {args.max_size_gb} GB\n")

    if args.all:
        walk_and_download(args.base_url, args.drive, args.path, args.out, session, args.password, args.delay, args.page_size, args.page_delay, max_size_bytes)
        print("\nDone.")
        return

    print(f"Will fetch {len(SELECTED_FOLDERS)} selected folders directly (not listing the full parent folder).")

    if args.list_only:
        print("\n--list-only set: not downloading. Planned folders:")
        for name in SELECTED_FOLDERS:
            print(f"  - {args.path.rstrip('/')}/{name}")
        return

    failed = []
    for i, name in enumerate(SELECTED_FOLDERS, 1):
        remote_child = args.path.rstrip("/") + "/" + name
        local_child = os.path.join(args.out, name)
        print(f"\n=== [{i}/{len(SELECTED_FOLDERS)}] {remote_child} ===")
        try:
            walk_and_download(args.base_url, args.drive, remote_child, local_child, session, args.password, args.delay, args.page_size, args.page_delay, max_size_bytes)
        except Exception as e:
            print(f"  FAILED to process '{remote_child}': {e}")
            failed.append(name)
        time.sleep(args.delay)  # pace out between top-level folders too

    print("\nDone.")
    if failed:
        print(f"\n{len(failed)} folder(s) failed and were skipped (re-run just these later if needed):")
        for name in failed:
            print(f"  - {name}")


if __name__ == "__main__":
    main()
