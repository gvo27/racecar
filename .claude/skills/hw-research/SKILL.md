---
name: hw-research
description: Use when you research the facts of an electronic part for this car (datasheet, pinout, ratings, I2C address, current or voltage limit, errata) for a sensor, regulator, motor driver or module, or an ESP32 firmware, micro-ROS or ROS 2 API at the pinned stack version. For part choice on a board use pcb-parts. Not for general software tools or agent tooling.
---

# Hardware and firmware research

This skill is the research procedure for electronic parts, datasheets, and the pinned firmware and ROS stack of this repo. For other research, the rules in "Research rules" still apply. Do not run two research procedures for one question.

## Research rules
- A search query or a URL contains only public names: part numbers, tool names, repository names, and error text without private parts. Never send a secret, a private hostname or address, an internal project name, or file content.
- Primary sources are the truth: items 1 to 3 of "Sources, in this order". Every other source, item 4 also, is a lead. A primary source must confirm each claim from a lead.
- Each fact has its link, its revision or version, and the date that you read it. If you cannot find a fact, write "not found". Do not guess.
- Do not state a rating, a pinout, or an API from memory.

## Sources, in this order
0. **The repo first.** Read the note `docs/datasheets/<kind>_<model>.md` and the archived PDF, if they exist. The note is a lead: confirm each value that you use on the PDF page or the primary source. If they disagree, the primary source wins. Use the web only for the facts that the repo does not give.
1. **The manufacturer datasheet** of the exact part number, and its revision. A distributor page is a lead, not the source. For a module (for example a Pololu regulator), the module vendor page and its schematic are primary for the module, and the IC datasheet is primary for the IC.
2. **Errata and application notes** of the manufacturer for the same part and revision.
3. **The pinned firmware and ROS versions.** Read the docs or the tagged source of the versions in `docs/dependencies.md` (section "Stack pins"). If a page is for a different major version, say so.
4. **Distributor parametric search** (LCSC, DigiKey, Mouser) to find candidates, stock and price. Then go back to step 1 for each candidate.

## Datasheets through kicad-happy
The plugin `kicad-happy@kicad-happy` is off by default. Enable it for the session first (`.claude/rules/plugins.md`).

1. Download the PDFs with the kicad-happy distributor skills. `lcsc` needs no API key. `digikey`, `mouser` and `element14` need keys in user scope. Never put a key in the repo.
   - From a schematic: `sync_datasheets_lcsc.py <file.kicad_sch>`.
   - From a list of part numbers: `sync_datasheets_lcsc.py --mpn-list <file> --output <dir>`.
   - Run the scripts in the KiCad image (`rccar-kicad:local`), not with the host python3. They use the Python standard library and call the network. Example:
     ```
     KH=$(ls -d ~/.claude/plugins/cache/kicad-happy/kicad-happy/* | sort | tail -1)
     docker run --rm --user $(id -u):$(id -g) -e HOME=/tmp -v "$PWD":"$PWD" -v "$KH":"$KH":ro -w "$PWD" rccar-kicad:local \
       python3 "$KH/skills/lcsc/scripts/sync_datasheets_lcsc.py" --mpn-list build/mpns.txt --output build/datasheets
     ```
   - Put the downloads under `build/` (not committed). Archive only the PDF that the project uses, in `docs/datasheets/`.
2. Extract the structured specs with the kicad-happy `datasheets` skill (per-MPN cache, quality score). Follow the extraction procedure in that skill (`plan_extraction.py`, then `merge_results.py`).
3. Read the extraction as a lead. Check each value that the project uses against the PDF page, and write the page number.

## Output into the repo
- One note for each part model: `docs/datasheets/<kind>_<model>.md` (for example `rangefinder_lidar_lite_v4.md`). The form of the note is owned by skill `pcb-parts`, section "Store a datasheet note". A part with `tuning.toml` keys also gets a map from datasheet values to the keys.
- A new sensor also gets `.claude/rules/<sensor>.md` (`.claude/rules/claude-tooling.md`).
- A value goes into `tuning.toml` or a schematic field only when it is confirmed. Unknown stays `TBD`.
- Part choice for a board: hand over to the skill `pcb-parts` with the summary.

## Red flags (hardware)
- A clone or a "compatible" module with a different revision than the datasheet.
- A rating from a product listing, not from the datasheet (current, voltage, temperature).
- A logic level above 3.3 V on an ESP32 pin. A sensor that needs power from the ESP32.
- A pinout that only a forum post or a photo gives.
- A datasheet from a mirror or an aggregator site, not from the manufacturer domain. Its revision can be old.
- An API example for arduino-esp32 3.x or ESP-IDF 5.x.

## Report
Use these parts, in this order:
1. The answer or the recommendation, in one or two sentences.
2. Evidence: for each part, the part number with the revision. For each fact, the primary-source link, the revision or version, the page or section, and the date that you read it.
3. A comparison table when there are candidates. Give each rejected candidate a one-line reason.
4. Uncertainty: each claim that has only a lead, and each conflict between sources. If a doc and the tagged source disagree, the source wins. Write "not verified on the bench" for each value that the bench has not confirmed.
5. Missing evidence: what you did not find, and where you looked.
6. The recommendation and its trade-offs. The owner decides.


## Verify
- Each fact has a primary source: the link, the revision or version, and the page or section.
- Read each value that the project uses again on the source page before you write it to the repo.
- A fact without a source is "not found", not a guess.
