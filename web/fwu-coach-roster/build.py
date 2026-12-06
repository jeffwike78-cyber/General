#!/usr/bin/env python3
"""Build the FW United college-coach roster site.

Steps (all automatic):
  1. Pull this week's games for every age group from the MLS NEXT Tracker feed.
  2. Read player data from data/players.json (made by `node scrape_sr.js`).
  3. Apply hand edits from config.json "overrides" (jersey numbers, positions, ...).
  4. Download logos and player photos into site/img/.
  5. Write site/index.html (the coach page) and print/<team>.html (QR sheets).

Run:  python3 build.py            (use --offline to skip downloads)
      python3 build.py --config config-girls.json   (another team/site)
"""
import json, re, subprocess, sys, hashlib
from datetime import datetime, timezone
from pathlib import Path
from io import BytesIO

from PIL import Image
import qrcode

ROOT = Path(__file__).resolve().parent
OFFLINE = "--offline" in sys.argv
CONFIG = sys.argv[sys.argv.index("--config") + 1] if "--config" in sys.argv else "config.json"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
cfg = json.loads((ROOT / CONFIG).read_text())
SITE, PRINT, DATA = ROOT / cfg.get("site_dir", "site"), ROOT / cfg.get("print_dir", "print"), ROOT / "data"
IMG = SITE / "img"


def fetch(url):
    return subprocess.run(["curl", "-sSL", "--max-time", "30", "-A", UA, url],
                          check=True, capture_output=True).stdout


def save_image(url, name, size, square=True):
    """Download url, fit into size px, save as site/img/name. Returns relative path or ''."""
    out = IMG / name
    if not out.exists():
        if OFFLINE or not url:
            return ""
        try:
            im = Image.open(BytesIO(fetch(url)))
        except Exception as e:  # unreadable image: skip it
            print("  image skipped", url[:80], e)
            return ""
        im = im.convert("RGBA")
        if square:  # centre-crop photos to a square
            w, h = im.size; s = min(w, h)
            im = im.crop(((w - s) // 2, max(0, (h - s) // 4), (w - s) // 2 + s, max(0, (h - s) // 4) + s))
        im.thumbnail((size, size))
        if name.endswith(".jpg"):
            bg = Image.new("RGB", im.size, (20, 24, 21)); bg.paste(im, mask=im.split()[3]); bg.save(out, quality=82)
        else:
            im.save(out, optimize=True)
    return "/img/" + name


POS = {"Goalkeeper": ("GK", "GK"), "Defense": ("D", "DEF"), "Midfield": ("M", "MID"), "Forward": ("F", "FWD")}


def clean(v):
    v = (v or "").strip()
    if v in ("-", "–", "—"):
        return ""
    if v.isupper() and len(v) > 3:  # "WARSAW, IN" -> "Warsaw, IN"
        v = " ".join(w if len(w.strip(",")) <= 2 else w.capitalize() for w in v.split())
    return v[0].upper() + v[1:] if v else v


def norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())


def players_for(team):
    """Who is on a team: the TeamSnap list in config ("roster") decides. A team without one
    falls back to the SportsRecruits grad year, minus anyone on another team's TeamSnap list.
    Uniform #: manual override, else TeamSnap, else SportsRecruits. Details come from SportsRecruits."""
    by_grad = {t["grad"]: t["key"] for t in cfg["teams"]}
    raw = json.loads((DATA / cfg.get("players_file", "players.json")).read_text())
    nums = {}
    numfile = cfg.get("sr_numbers_file", "sr_team_numbers.json")
    for t in (json.loads((DATA / numfile).read_text()).values() if numfile else []):
        for p in t["players"]:
            if p.get("num") is not None and str(p["num"]) != "":
                nums[p["sr"]] = str(p["num"])
    ov = cfg.get("overrides", {})
    roster = {norm(r["name"]): r for r in team.get("roster", [])}
    by_slug = {r["sr"]: norm(r["name"]) for r in team.get("roster", []) if r.get("sr")}
    elsewhere = {norm(r["name"]) for t in cfg["teams"] if t["key"] != team["key"] for r in t.get("roster", [])}
    out, seen, found = [], set(), set()
    for p in raw:
        slug = p["sr"].rstrip("/").split("/")[-1]
        o = ov.get(slug, {})
        key = by_slug.get(slug) or norm(o.get("name", p["name"]))
        if slug in seen or key in found or o.get("hide"):
            continue
        if roster:
            if key not in roster:
                continue
        elif key in elsewhere or (o.get("team") or by_grad.get(clean(p["grad"]))) != team["key"]:
            continue
        seen.add(slug); found.add(key)
        grad = clean(o.get("grad") or p["grad"])
        ts = str(roster.get(key, {}).get("num", ""))
        sr_n = str(p.get("clubNum") or nums.get(p["sr"], ""))
        if ts and sr_n and ts != sr_n:
            print(f"  ! {p['name']}: TeamSnap #{ts} vs SportsRecruits #{sr_n} (using TeamSnap)")
        pos = "" if p["pos"] == p["name"] else p["pos"]
        pos = o.get("pos", pos)
        parts = [s.strip() for s in pos.split(",") if s.strip() in POS]
        hs = re.sub(r"\s+", " ", p.get("hs", "")).strip()
        if hs.lower() in ("high school team",):
            hs = ""
        out.append({
            "id": p["sr"],
            "n": str(o.get("num") or ts or sr_n),
            "name": o.get("name") or roster.get(key, {}).get("name") or p["name"],
            "grad": grad,
            "pos": " / ".join(POS[x][1] for x in parts),
            "g": POS[parts[0]][1] if parts else "",
            "ht": clean(o.get("ht", p.get("ht", ""))),
            "foot": {"R": "Right", "L": "Left"}.get(o.get("foot", p.get("foot", "")), ""),
            "hs": o.get("hs", hs),
            "home": clean(o.get("home", p.get("home", ""))),
            "sr": p["sr"],
            "video": bool(p.get("video")),
            "photo": save_image(p.get("photo", ""), f"p-{slug}.jpg", 240) if p.get("photo") else "",
            "email": o.get("email", ""),
        })
    for k, r in roster.items():
        if k not in found:  # on TeamSnap, no SportsRecruits profile: name, number, grad if confirmed
            if not r.get("no_profile_ok", True):
                print(f"  ! {r['name']} has no SportsRecruits profile match")
            out.append({"id": "n:" + k, "n": str(r.get("num", "")), "name": r["name"], "grad": r.get("grad", ""),
                        "pos": "", "g": "", "ht": "", "foot": "", "hs": "", "home": "", "sr": "", "video": False,
                        "photo": "", "email": ""})
    out.sort(key=lambda x: (x["n"] == "", int(x["n"]) if x["n"].isdigit() else 0, x["name"]))
    return out


def games_for(t):
    if not cfg["event"].get("tracker", True):  # no league feed: matches typed into config
        return sorted(t.get("matches", []), key=lambda g: g["t"]), t.get("group", "")
    age = t["age"]
    path = DATA / f"tracker_{age}.json"
    if not OFFLINE:
        path.write_bytes(fetch(f"https://mlsnexttracker.com/api/fest?age={age}&division={cfg['event']['division']}"))
    d = json.loads(path.read_text())
    me, games, group = cfg["club"]["tracker_name"], [], ""
    for b in d["brackets"]:
        if b.get("nick") != cfg["event"]["division"]:
            continue
        for g in b.get("groups", []):
            for m in g.get("matches", []):
                if me not in (m.get("home"), m.get("away")):
                    continue
                group = group or (m.get("bracket") or "")
                home = m["home"] == me
                opp = m["away"] if home else m["home"]
                ologo = m.get("awayLogo" if home else "homeLogo") or ""
                lname = "o-" + hashlib.md5(opp.encode()).hexdigest()[:10] + ".png"
                hs, as_ = m.get("homeScore"), m.get("awayScore")
                games.append({
                    "t": m["startTime"], "field": m.get("field", ""), "opp": opp,
                    "logo": save_image(re.sub(r"&w=\d+&h=\d+", "&w=200&h=200", ologo), lname, 160, square=False) if ologo else "",
                    "us": (hs if home else as_), "them": (as_ if home else hs),
                    "stage": m.get("stage", ""),
                })
    games.sort(key=lambda x: x["t"])
    return games, group


def qr_svg(url):
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_Q, border=0, box_size=10)
    q.add_data(url); q.make(fit=True)
    m = q.get_matrix(); n = len(m)
    rects = "".join(f'<rect x="{x}" y="{y}" width="1.02" height="1.02"/>' for y, row in enumerate(m) for x, v in enumerate(row) if v)
    return f'<svg viewBox="0 0 {n} {n}" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg"><g fill="#111">{rects}</g></svg>'


def main():
    IMG.mkdir(parents=True, exist_ok=True); PRINT.mkdir(exist_ok=True)
    crest = Image.open(DATA / "crest_src.png").convert("RGBA")
    bbox = crest.getbbox(); crest = crest.crop(bbox); crest.thumbnail((360, 360)); crest.save(IMG / "crest.png", optimize=True)
    trk = cfg["club"]["tracker_name"].lower().replace(" ", "-")
    teams = []
    for t in cfg["teams"]:
        print("team", t["age"])
        games, group = games_for(t)
        teams.append({**t, "group": group, "games": games, "players": players_for(t),
                      "tracker": f"https://mlsnexttracker.com/fest/{t['key']}/{cfg['event']['division']}/{trk}" if cfg["event"].get("tracker", True) else "",
                      "url": f"{cfg['base_url']}{t['key']}/", "pdf": f"/{t['key']}/FWU-{t['age']}-roster.pdf"})
    data = {"club": cfg["club"], "event": cfg["event"], "staff": cfg.get("staff", []), "support": cfg.get("support", {}),
            "analytics": {"label": cfg.get("analytics", {}).get("label", "")},
            "contact_note": cfg.get("contact_note", "Message any player through the Message button on their SportsRecruits profile (college coach login)."),
            "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "teams": teams}
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = (ROOT / "template.html").read_text().replace("/*__DATA__*/null", blob)
    gc = cfg.get("analytics", {}).get("goatcounter", "")
    if gc:  # GoatCounter: cookieless visit counts; ?src=qr on the printed QR marks scans
        label = json.dumps(cfg["analytics"].get("label", ""))
        html = html.replace("<!--GCCFG-->", f'<script>window.goatcounter={{path:function(){{return {label}+location.pathname}}}}</script>\n')
        html = html.replace("<!--ANALYTICS-->", f'<script data-goatcounter="https://{gc}.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>')
    html = html.replace("<!--GCCFG-->", "").replace("<!--ANALYTICS-->", "")
    (SITE / "index.html").write_text(html)
    for t in teams:  # one real page per team, so each QR opens its own squad
        (SITE / t["key"]).mkdir(exist_ok=True)
        (SITE / t["key"] / "index.html").write_text(html)
    ptpl = (ROOT / "print_template.html").read_text()
    for t in teams:
        page = ptpl.replace("/*__DATA__*/null", json.dumps({"team": t, "club": cfg["club"], "event": cfg["event"], "staff": cfg.get("staff", []),
                                       "bullet1": cfg.get("print_bullet1", "Every player's SportsRecruits profile and film"),
                                       "footer": cfg.get("print_footer", "Message players through their SportsRecruits profile.")}, ensure_ascii=False).replace("</", "<\\/"))
        page = page.replace("<!--QR-->", qr_svg(t["url"] + "?src=qr")).replace("/img/", f"../{SITE.name}/img/").replace('"img/', f'"../{SITE.name}/img/')
        (PRINT / f"{t['key']}.html").write_text(page)
    for t in teams:
        print(f"  {t['age']}: {len(t['players'])} players, {sum(1 for p in t['players'] if p['n'])} with numbers, {len(t['games'])} games")
    print("built", SITE / "index.html")


if __name__ == "__main__":
    main()
