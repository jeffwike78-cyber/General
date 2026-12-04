# FW United college-coach roster

A mobile page college coaches open by scanning a QR code on the sideline. It has one view per age group (`#u15`, `#u16`, `#u17`, `#u19`) and shows:

- the next match
- a jersey-number and name finder
- each player's SportsRecruits profile and film
- the games with live result status
- a donation button

## Where the data comes from (nothing typed by hand)

| What | Source |
|---|---|
| Games, fields, scores | MLS NEXT Tracker JSON feed (`/api/fest?age=U19&division=adshowcase`) |
| Players, grad year, position, height, foot, high school, club #, photo | Public SportsRecruits team pages and athlete profiles (`node scrape_sr.js`) |
| Corrections (jersey #, position, email, hide a player, move a player's team via `grad`) | `config.json` → `overrides`, keyed by the profile slug (e.g. `caleb_wike`) |

Players are assigned to a team by graduation year (2027 U19, 2028 U17, 2029 U16, 2030 U15).

## Refresh everything

```bash
node scrape_sr.js        # re-read SportsRecruits (about 2 minutes)
python3 build.py         # pull schedules/scores, images, write site/ and print/
node make_pdfs.js        # QR sheets as PDFs
```

`base_url` in `config.json` is what the QR codes point to. Change it when the site moves to its permanent address, then rebuild the PDFs.
