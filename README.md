# Garmin HR → Subsurface

Inject heart-rate data recorded by a **Garmin** watch into the matching dive of
a **[Subsurface](https://subsurface-divelog.org/)** dive log.

Many divers wear a Garmin watch *and* a separate dive computer. The dive
computer records depth and time but no heart rate, while the watch records heart
rate as a separate activity. This tool lines the two up by time and copies the
Garmin heart-rate samples into your Subsurface dives.

It works entirely from **local files** — you export the relevant activities from
Garmin Connect as `.fit` files into a folder alongside your Subsurface file, and
the tool does the rest. See
[Why local files instead of Garmin Connect online?](#why-local-files-instead-of-garmin-connect-online)
for the reasoning.

> The original Subsurface file is **never modified**. A new copy is written
> alongside it with an `_hr` suffix (e.g. `dives.ssrf` → `dives_hr.ssrf`).

---

## How it works

You give the tool a **working folder**. In it, it finds the single Subsurface
file and every `.fit` file, then:

1. For every dive, checks whether heart-rate (`heartbeat`) data is already
   present. If so, the dive is recorded as done in a JSON state file and skipped.
2. For dives without heart rate (and not flagged *ignored*), looks for a `.fit`
   activity that overlaps the dive in time. All times are compared in **UTC** —
   the dive's naive local time is converted using the activity's own UTC offset
   (from the FIT `local_timestamp`).
3. If an overlapping activity **with** heart-rate data is found, only the
   heart-rate samples covering the dive's time window are injected into the dive.
4. If no activity is found, you are asked whether to permanently *ignore* the
   dive (so it is skipped on future runs).
5. Once every dive is processed, the `_hr` copy is written.

A JSON **state file** (`<logname>_hrstate.json`, next to your dive log) tracks
each dive number as either:

- `hr_present` — heart-rate data is present (already there or injected) and the
  dive can be ignored on subsequent runs, or
- `ignored` — flagged as ignored because heart-rate data will never be available.

---

## Why local files instead of Garmin Connect online?

The natural design would be to log in to your Garmin Connect account and pull the
activities automatically — no manual exporting. We tried hard to do exactly that
and it does not work reliably:

- Garmin Connect's **login (SSO) endpoints sit behind Cloudflare's bot
  protection**. Automated logins — whether via the
  [`garminconnect`](https://pypi.org/project/garminconnect/) library or a plain
  HTTP client — are met with an **`HTTP 403` bot challenge** before the
  credentials are even checked. This is especially aggressive from datacenter,
  VPN, and some ISP/router IPs.
- We also tried driving a **real browser with Playwright** (a genuine Chromium
  instance, which normally clears Cloudflare). In our environment even that was
  blocked, and at best it would require a fragile, manual, interactive login on
  every run — not something that can be shipped as a turnkey AppImage/`.exe`.

So we settled on the **local `.fit` workflow**: it is fully offline, has no
authentication to break, nothing leaves your machine, and the `.fit` files are
the same data Garmin would have served anyway. The only cost is exporting the
activities by hand (a few clicks each).

### Got a better idea? 🙏

If you know a **robust, automatable way to read activities from Garmin Connect**
— one that survives the Cloudflare challenge without manual interaction on every
run — we'd love to hear it. Please
[open an issue](../../issues) or a pull request describing the approach. Things
we'd be especially interested in:

- a token/cookie flow that stays valid across runs and doesn't trip the bot
  challenge;
- an officially supported Garmin API or OAuth path for personal data export;
- any headless-browser technique that reliably passes Cloudflare from arbitrary
  IPs.

If a dependable method exists, we're happy to add it as an *optional* online mode
on top of the local-file workflow.

---

## My workflow

The end-to-end routine this tool is built for:

1. **Record the dive** with the dive computer *and* a Garmin watch paired with an
   HR (heart-rate) chest band.
2. **Sync the dive into Subsurface on mobile.** The matching Garmin activity is
   synced automatically (to Garmin Connect).
3. On the computer, **sync the local Subsurface instance with the cloud** so the
   new dive is present locally.
4. **Export the whole Subsurface logbook** to a `.ssrf` file in a working folder.
5. **Export the relevant Garmin activities as `.fit` files** into that same
   folder (see below).
6. **Run `garmin_hr_to_subsurface`** on the folder — it produces a
   `<logbook>_hr.ssrf` copy with the heart-rate data injected.
7. **Open the newly created `_hr` logbook** in Subsurface to review it.
8. **Synchronise back to the cloud.**

---

## Exporting the Garmin `.fit` files

1. Sign in to [Garmin Connect](https://connect.garmin.com).
2. Open each activity that corresponds to a dive.
3. Use the gear/`⚙` menu → **Export Original** to download the `.fit` file.
4. Drop the downloaded `.fit` files into the same folder as your Subsurface
   `.ssrf` file.

You can export as many activities as you like; the tool matches each dive to the
right one by time.

---

## Getting the application

Pre-built, dependency-free binaries are produced by GitHub Actions on every push
and attached to tagged releases. You do **not** need Python installed to use
them.

### Linux — AppImage

1. Go to the [**Releases**](../../releases) page (or the **Actions** tab → latest
   run → *Artifacts* for unreleased builds) and download the AppImage. Its name
   includes the version, e.g. `garmin-hr-to-subsurface-v1.0.1-x86_64.AppImage`.
2. Make it executable and run it on your working folder (substitute the version
   you downloaded):

   ```bash
   chmod +x garmin-hr-to-subsurface-v1.0.1-x86_64.AppImage
   ./garmin-hr-to-subsurface-v1.0.1-x86_64.AppImage ~/dives/2025-red-sea/
   ```

   The AppImage is built against glibc 2.17 (CentOS 7), so it runs on any
   reasonably modern Linux distribution (glibc 2.17+).

### Windows — .exe

1. From [**Releases**](../../releases) (or **Actions** → *Artifacts*) download the
   `.exe`. Its name includes the version, e.g. `garmin-hr-to-subsurface-v1.0.1.exe`.
2. Open a terminal (PowerShell or `cmd`) and run it on your working folder
   (substitute the version you downloaded):

   ```powershell
   .\garmin-hr-to-subsurface-v1.0.1.exe C:\dives\2025-red-sea\
   ```

   On first launch Windows SmartScreen may warn about an unrecognised app
   (the binary is unsigned); choose *More info → Run anyway*.

---

## Usage

```text
garmin-hr-to-subsurface [FOLDER] [options]

positional arguments:
  FOLDER                 Working folder containing the .ssrf file and .fit
                         files (default: the current directory).

options:
  --state PATH           Path to the JSON state file.
  --output PATH          Path for the generated '*_hr' file.
  --utc-offset HOURS     UTC offset to assume for .fit files that lack their
                         own local timestamp (e.g. 2 for UTC+2). Default: 0.
  --ignore-unmatched     Auto-flag dives without a matching activity as ignored.
  --non-interactive      Never prompt; skip unmatched dives instead of asking.
  --version              Show the version and exit.
```

### Example run

```bash
$ cd ~/dives/2025-red-sea && garmin-hr-to-subsurface
Found Subsurface file 'dives.ssrf' and 6 .fit file(s) in /home/you/dives/2025-red-sea.
Loaded 6 activities (6 with heart-rate data).
Dive #247: injected 1537 heart-rate samples from '12345678901_ACTIVITY.fit'.
Dive #248 (2025-05-12 18:59): no matching .fit activity with heart-rate data.
  Flag dive #248 as permanently ignored? [y/N]: y
Wrote /home/you/dives/2025-red-sea/dives_hr.ssrf
Summary: 1 injected, 12 already had HR, 1 ignored, 0 left unmatched.
```

Import the generated `dives_hr.ssrf` back into Subsurface (or open it directly)
to see the heart-rate track on your dives.

> **Timezones.** Most Garmin `.fit` files include a local timestamp, so the UTC
> offset is detected automatically. For files that don't, pass `--utc-offset`
> (the offset of the location where you were diving).

---

## Data locations

| What | Location |
|------|----------|
| Generated dive log | `<logname>_hr.ssrf` (next to the original) |
| Per-dive state | `<logname>_hrstate.json` (next to the dive log) |

Nothing else is written, and nothing leaves your machine.

---

## Development

Requires Python ≥ 3.9.

```bash
python -m venv venv && source venv/bin/activate
pip install -e ".[dev]"

# Run the test suite (enforces ≥ 80% coverage)
pytest

# Run from source against a folder
python -m garmin_hr_to_subsurface ~/dives/2025-red-sea/
```

The test suite generates real `.fit` files on the fly (via `fit-tool`) and reads
them back, so it exercises the full FIT → Subsurface path offline.

### Building binaries locally

```bash
# Linux AppImage  -> dist/garmin-hr-to-subsurface-x86_64.AppImage
bash packaging/build_appimage.sh

# Windows .exe (run on Windows) -> dist/garmin-hr-to-subsurface.exe
pyinstaller --onefile --name garmin-hr-to-subsurface packaging/main.py
```

Set `VERSION=$(git describe --tags --always)` before the AppImage build to embed
the version in the filename (`…-<version>-x86_64.AppImage`); CI does this for both
artefacts automatically.

The CI pipeline (`.github/workflows/build.yml`) runs the tests first and only
builds the AppImage and `.exe` if they pass.

---

## Dependencies

- [`fitparse`](https://pypi.org/project/fitparse/) ≥ 1.2.0 — reads Garmin `.fit`
  files.
