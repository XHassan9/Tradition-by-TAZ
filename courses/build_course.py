#!/usr/bin/env python3
"""Build a course-branded TAZ golf suite from the Tradition template.

Usage: python3 courses/build_course.py courses/<slug>.json
Writes to c/<slug>/ in the repo root (served at tradition.usetaz.com/c/<slug>/).
"""
import json, re, sys, os, io, base64

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_URL = "https://tradition.usetaz.com/c/{slug}/"

PAGES = [
    ("Tradition_Course_Companion.html", "Course_Companion.html", "Course companion", "Golfers scan, get yardages, order food"),
    ("Tradition_Course_Companion_QR.html", "Course_Companion_QR.html", "Companion QR launcher", "Clubhouse QR sign that opens the companion"),
    ("Tradition_Rewards_App.html", "Rewards_App.html", "Rewards app", "Points, tiers, tee times, events"),
    ("Tradition_Snack_Bar_Portal.html", "Snack_Bar_Portal.html", "Grill POS", "Themed register, pickup numbers, kitchen"),
    ("Tradition_Ranger_Starter.html", "Ranger_Starter.html", "Ranger and starter", "Pace of play and first tee"),
    ("Tradition_Clubhouse_Screen.html", "Clubhouse_Screen.html", "Clubhouse TV", "Leaderboard, weather, lightning radar"),
    ("Tradition_Admin_Board.html", "Admin_Board.html", "GM admin board", "Everything in one view"),
    ("Tradition_Live_Demo.html", "Live_Demo.html", "Live day simulation", "Run a full day of golf on every screen"),
]


def js_tees(tees):
    rows = []
    for t in tees:
        rows.append(" {n:%s,c:%s,hc:%s,rs:%s,y:%s}" % (json.dumps(t["n"]), json.dumps(t["c"]), json.dumps(t["hc"]),
                                                     json.dumps(t["rs"], ensure_ascii=False), json.dumps(t["y"])))
    return "const TEES=[ // " + "scorecard\n" + ",\n".join(rows) + "];"


def build(cfg_path):
    cfg = json.load(open(cfg_path))
    here = os.path.dirname(os.path.abspath(cfg_path))
    slug, cid, name = cfg["slug"], cfg["id"], cfg["name"]
    out = os.path.join(ROOT, "c", slug)
    os.makedirs(out, exist_ok=True)
    m = cfg["map"]
    geo = open(os.path.join(here, m["geo_file"])).read().strip().replace(";", ";\\n")
    base = BASE_URL.format(slug=slug)
    par = json.dumps(cfg["par"]).replace(" ", "")
    si = json.dumps(cfg["si"]).replace(" ", "")
    phone = cfg["phone"]
    phone_dash = re.sub(r"\D", "", phone)
    phone_dash = f"{phone_dash[:3]}-{phone_dash[3:6]}-{phone_dash[6:]}"

    # ordered literal replacements (longest / most specific first)
    lit = [
        ("Tradition_by_TAZ_Start_Here.html", "index.html"),
        ("https://tradition.usetaz.com/", base),
        ("tradition.usetaz.com", base.replace("https://", "").rstrip("/")),
        ("traditiongolfclub.bookings.courserev.ai", cfg["website"]),
        ("thetraditiongolfclub.com", cfg["website"]),
        ("Tradition_", ""),
        ("3800 Prosperity Church Road", cfg["address"]),
        ("3800 Prosperity Church Rd", cfg["address"]),
        ("(704) 503-7529", phone),
        ("704-503-7529", phone_dash),
        ("John Cassell, II", cfg["designer"]),
        ("The Tradition Golf Club", cfg["full_name"]),
        ("THE TRADITION", name.upper()),
        ("The Tradition", name),
        ("the Tradition", name),
        ("Tradition", name),
        ("Pub &amp; Grill", cfg["grill"].replace("&", "&amp;")),
        ("Pub & Grill", cfg["grill"]),
        ("Fifteen Toptracer", "Covered " + cfg["range"]),
        ("Toptracer", cfg["range"]),
        ("#841617", cfg["colors"]["primary"]),
        ("#5e0f10", cfg["colors"]["primary_dark"]),
        ("PAR18=[4,4,5,4,3,4,4,3,5,4,3,4,4,5,3,4,4,5]", "PAR18=" + par),
        ("lo+80.7775", "lo+%s" % (-m["lon0"])),
        ("la-35.3445", "la-%s" % m["lat0"]),
        ("const LAT=35.354,LON=-80.812", "const LAT=%s,LON=%s" % (cfg["lat"], cfg["lon"])),
        ("KX=.816,GH=930,GW=1640", "KX=%s,GH=%s,GW=%s" % (m["kx"], m["gh"], m["gw"])),
    ]
    report = []
    for src, dst, title, sub in PAGES:
        t = open(os.path.join(ROOT, src), encoding="utf-8").read()
        # geometry + scorecard blocks
        t = re.sub(r'const GEO="[^"]*";', lambda _: 'const GEO="' + geo + '";', t)
        t = re.sub(r"const PAR=\[[\d,]+\], SI=\[[\d,]+\]", "const PAR=%s, SI=%s" % (par, si), t)
        t = re.sub(r"const TEES=\[.*?\]\}\];", lambda _: js_tees(cfg["tees"]), t, flags=re.S)
        for a, b in lit:
            t = t.replace(a, b)
        # lowercase ids: storage keys, file names, Supabase club id
        t = re.sub(r"(?<![A-Za-z])tradition(?![A-Za-z])", cid, t)
        t = t.replace("<title>", "<title>", 1)
        left = len(re.findall(r"Tradition|tradition|Prosperity|Toptracer|Cassell", t))
        open(os.path.join(out, dst), "w", encoding="utf-8").write(t)
        report.append((dst, left))

    # course hub page with QR codes
    import qrcode
    def qr_svg(url):
        img = qrcode.make(url, box_size=8, border=2)
        b = io.BytesIO(); img.save(b, format="PNG")
        return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

    c1, c2 = cfg["colors"]["primary"], cfg["colors"]["primary_dark"]
    cards = "".join(
        f'<a class="card" href="{dst}"><b>{title}</b><span>{sub}</span></a>' for _, dst, title, sub in PAGES)
    hub = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{cfg['full_name']} · by TAZ</title>
<link href="https://fonts.googleapis.com/css2?family=Libre+Caslon+Text:wght@400;700&family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
body{{margin:0;font-family:Inter,sans-serif;background:#f5f2ec;color:#1f1b18}}
header{{background:{c2};color:#fff;padding:48px 24px 40px;text-align:center}}
header .k{{letter-spacing:3px;font-size:12px;color:#c9a14a;font-weight:700}}
header h1{{font-family:'Libre Caslon Text',serif;font-size:40px;margin:10px 0 6px}}
header p{{margin:0;opacity:.85}}
main{{max-width:980px;margin:0 auto;padding:28px 20px 60px}}
.qrs{{display:flex;gap:20px;justify-content:center;flex-wrap:wrap;margin:-56px 0 28px}}
.q{{background:#fff;border-radius:16px;padding:16px;text-align:center;box-shadow:0 6px 24px rgba(0,0,0,.12)}}
.q img{{width:170px;height:170px;display:block}} .q b{{display:block;margin-top:8px;color:{c1}}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px}}
.card{{display:block;background:#fff;border:1px solid #e4e0d8;border-left:5px solid {c1};border-radius:12px;padding:16px 18px;text-decoration:none;color:inherit}}
.card b{{display:block;font-size:17px;color:{c2}}} .card span{{font-size:14px;color:#6f6a64}}
.card:hover{{border-color:{c1}}}
footer{{text-align:center;font-size:12px;color:#8a837a;padding:20px}}
</style></head><body>
<header><div class="k">{cfg['full_name'].upper()} · BY TAZ</div><h1>{name}, connected.</h1>
<p>{cfg['address']} · {cfg['city']} · {phone}</p></header>
<main>
<div class="qrs">
<div class="q"><img src="{qr_svg(base + 'Course_Companion.html')}" alt="QR code for the course companion"><b>Scan: Course companion</b></div>
<div class="q"><img src="{qr_svg(base + 'Rewards_App.html')}" alt="QR code for the rewards app"><b>Scan: {name} Rewards</b></div>
</div>
<div class="grid">{cards}</div>
</main>
<footer>Live project by TAZ · usetaz.com · {cfg['sources']}</footer>
</body></html>"""
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(hub)
    return out, report


if __name__ == "__main__":
    out, rep = build(sys.argv[1])
    print("built", out)
    for f, left in rep:
        print(f"  {f:28s} leftover template words: {left}")
