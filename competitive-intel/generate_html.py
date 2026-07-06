"""Generate a static HTML dashboard from the competitive intel output."""
import json
import sys
import os
import html as html_lib
import re

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# Load data
competitors_json = []
dashboard_dir = "output/dashboard"
for f in sorted(os.listdir(dashboard_dir)):
    if f.endswith(".json") and f != "summary.json":
        with open(os.path.join(dashboard_dir, f), "r", encoding="utf-8") as fh:
            competitors_json.append(json.load(fh))

summary = {}
if os.path.exists(os.path.join(dashboard_dir, "summary.json")):
    with open(os.path.join(dashboard_dir, "summary.json"), "r", encoding="utf-8") as f:
        summary = json.load(f)

recs = []
if os.path.exists("output/recommendations.json"):
    with open("output/recommendations.json", "r", encoding="utf-8") as f:
        recs = json.load(f)

gaps = []
if os.path.exists("output/content_gaps.json"):
    with open("output/content_gaps.json", "r", encoding="utf-8") as f:
        gaps = json.load(f)

md_profiles = {}
comp_dir = "output/competitors"
if os.path.exists(comp_dir):
    for f in sorted(os.listdir(comp_dir)):
        if f.endswith(".md"):
            with open(os.path.join(comp_dir, f), "r", encoding="utf-8") as fh:
                content = fh.read()
                if content.startswith("---"):
                    parts = content.split("---", 2)
                    if len(parts) >= 3:
                        content = parts[2].strip()
                md_profiles[f.replace(".md", "")] = content


def e(text):
    return html_lib.escape(str(text)) if text else ""


def md_to_html(md):
    lines = md.split("\n")
    out = []
    in_list = False
    for line in lines:
        line = line.rstrip()
        if line.startswith("# "):
            if in_list: out.append("</ul>"); in_list = False
            out.append(f'<h2>{e(line[2:])}</h2>')
        elif line.startswith("## "):
            if in_list: out.append("</ul>"); in_list = False
            out.append(f'<h3>{e(line[3:])}</h3>')
        elif line.startswith("### "):
            if in_list: out.append("</ul>"); in_list = False
            out.append(f'<h4>{e(line[4:])}</h4>')
        elif line.startswith("* ") or line.startswith("- "):
            if not in_list: out.append("<ul>"); in_list = True
            text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", line[2:])
            out.append(f"<li>{text}</li>")
        elif line.strip() == "":
            if in_list: out.append("</ul>"); in_list = False
        else:
            if in_list: out.append("</ul>"); in_list = False
            text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", e(line))
            out.append(f"<p>{text}</p>")
    if in_list: out.append("</ul>")
    return "\n".join(out)


# Feature keys
feature_keys = list(competitors_json[0].get("features", {}).keys()) if competitors_json else []

# Count verdicts
build_count = len([r for r in recs if isinstance(r, dict) and r.get("verdict") == "BUILD"])
dd_count = len([r for r in recs if isinstance(r, dict) and "DOUBLE" in r.get("verdict", "").upper()])
monitor_count = len([r for r in recs if isinstance(r, dict) and r.get("verdict") == "MONITOR"])

# Start building HTML
html_parts = []
html_parts.append("""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Competitive Intelligence — Neatlogs</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,'Inter','Segoe UI',sans-serif;background:#0a0a0b;color:#d4d4d8;font-size:13px;line-height:1.5}
.wrap{max-width:1300px;margin:0 auto;padding:24px}
h1{font-size:16px;font-weight:600;color:#fff}
.meta{font-size:11px;color:#52525b;margin-top:2px}
.stats{display:flex;gap:28px;margin:20px 0;padding:12px 16px;background:#0f0f11;border:1px solid #1e1e21;border-radius:8px}
.stat{display:flex;align-items:baseline;gap:5px}
.stat b{font-size:20px}
.stat span{font-size:11px;color:#52525b}
.sh{font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:.05em;color:#71717a;margin:28px 0 10px;padding-bottom:6px;border-bottom:1px solid #1e1e21}
table{width:100%;border-collapse:collapse;font-size:12px;margin-bottom:8px}
th{text-align:left;padding:7px 10px;font-size:10px;text-transform:uppercase;letter-spacing:.04em;color:#52525b;font-weight:600;border-bottom:1px solid #1e1e21}
th.us{color:#34d399}
td{padding:5px 10px;border-bottom:1px solid #1e1e2150}
tr:hover td{background:#0f0f1180}
.fn{color:#a1a1aa;font-weight:500}
.d{display:inline-block;width:9px;height:9px;border-radius:50%}
.d-us{background:#34d399}
.d-w{background:#34d399}
.d-l{background:#f87171}
.d-p{background:#fbbf24}
.d-n{background:#3f3f46}
.d-m{background:#1c1c1e}
.legend{display:flex;gap:14px;font-size:10px;color:#52525b;margin-bottom:20px}
.legend i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:4px;vertical-align:middle}
.rg{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:20px}
.rc{padding:11px 13px;border-radius:6px;border:1px solid #1e1e21;background:#0f0f11}
.rc .v{font-size:9px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;margin-bottom:3px}
.rc .c{font-size:12px;font-weight:500;color:#e4e4e7;margin-bottom:3px}
.rc .r{font-size:11px;color:#71717a;line-height:1.4}
.rc .m{font-size:10px;color:#3f3f46;margin-top:5px}
.v-b{color:#f87171}.v-d{color:#34d399}.v-m{color:#fbbf24}.v-s{color:#52525b}
.gl{display:grid;gap:4px}
.gi{padding:9px 13px;background:#0f0f11;border:1px solid #1e1e21;border-radius:6px;display:flex;justify-content:space-between;align-items:center}
.gi .t{font-size:12px;color:#d4d4d8}
.gi .tp{font-size:10px;padding:2px 7px;border-radius:4px;background:#1e3a5f30;color:#93c5fd}
.cc{background:#0f0f11;border:1px solid #1e1e21;border-radius:8px;margin-bottom:10px;overflow:hidden}
.ch{padding:12px 14px;display:flex;align-items:center;gap:8px;cursor:pointer;user-select:none}
.ch:hover{background:#141416}
.ch h3{font-size:13px;font-weight:600;color:#fff}
.badge{font-size:9px;padding:2px 6px;border-radius:3px;font-weight:600;text-transform:uppercase}
.b-h{background:#dc262620;color:#f87171}.b-m{background:#f59e0b20;color:#fbbf24}.b-l{background:#10b98120;color:#34d399}
.ch .arr{margin-left:auto;font-size:10px;color:#3f3f46;transition:transform .2s}
.cb{display:none;padding:14px;font-size:11px;color:#a1a1aa;line-height:1.6;max-height:500px;overflow-y:auto;border-top:1px solid #1e1e21}
.cb h2{font-size:12px;font-weight:600;color:#e4e4e7;margin:14px 0 6px}
.cb h3{font-size:11px;font-weight:600;color:#d4d4d8;margin:10px 0 5px}
.cb h4{font-size:11px;font-weight:500;color:#a1a1aa;margin:8px 0 4px}
.cb ul{padding-left:14px;margin:4px 0}
.cb li{margin-bottom:2px}
.cb p{margin-bottom:5px}
.cb strong{color:#e4e4e7}
.cc.open .cb{display:block}
.cc.open .arr{transform:rotate(180deg)}
</style>
</head>
<body>
<div class="wrap">
""")

# Header
html_parts.append(f'<h1>Competitive Intelligence</h1>')
html_parts.append(f'<div class="meta">{len(md_profiles)} competitors profiled • Foundation layer</div>')

# Stats
html_parts.append(f'''<div class="stats">
<div class="stat"><b style="color:#fff">{len(md_profiles)}</b><span>profiled</span></div>
<div class="stat"><b style="color:#f87171">{build_count}</b><span>to build</span></div>
<div class="stat"><b style="color:#34d399">{dd_count}</b><span>moats</span></div>
<div class="stat"><b style="color:#fbbf24">{monitor_count}</b><span>monitoring</span></div>
<div class="stat"><b style="color:#60a5fa">{len(gaps)}</b><span>content gaps</span></div>
</div>''')

# Feature Matrix
if competitors_json and feature_keys:
    html_parts.append('<div class="sh">Feature Matrix</div>')
    html_parts.append('<table><thead><tr><th>Feature</th><th class="us">Us</th>')
    for c in competitors_json:
        html_parts.append(f'<th>{e(c.get("display_name", c.get("name", "?")))}</th>')
    html_parts.append('</tr></thead><tbody>')
    for feat in feature_keys:
        html_parts.append(f'<tr><td class="fn">{e(feat.replace("_", " ").title())}</td><td><span class="d d-us"></span></td>')
        for c in competitors_json:
            fd = c.get("features", {}).get(feat, {})
            has = fd.get("has", False)
            vs = fd.get("vs_neatlogs", "")
            if has == True:
                cls = "d-l" if vs in ("they_win", "stronger") else "d-w" if vs in ("we_win", "weaker", "they_lack") else "d-n"
            elif has == "partial":
                cls = "d-p"
            else:
                cls = "d-m"
            html_parts.append(f'<td><span class="d {cls}" title="{e(fd.get("detail", ""))}"></span></td>')
        html_parts.append('</tr>')
    html_parts.append('</tbody></table>')
    html_parts.append('<div class="legend"><span><i class="d d-w"></i>We win</span><span><i class="d d-l"></i>They win</span><span><i class="d d-p"></i>Partial</span><span><i class="d d-n"></i>Equal</span><span><i class="d d-m"></i>Missing</span></div>')

# Recommendations
if recs:
    html_parts.append('<div class="sh">Recommendations</div>')
    html_parts.append('<div class="rg">')
    for r in sorted(recs, key=lambda x: {"BUILD": 0, "DOUBLE DOWN": 1, "MONITOR": 2, "SKIP": 3}.get(x.get("verdict", ""), 4) if isinstance(x, dict) else 4):
        if not isinstance(r, dict) or "verdict" not in r:
            continue
        v = r.get("verdict", "").upper()
        vc = "v-b" if v == "BUILD" else "v-d" if "DOUBLE" in v else "v-m" if v == "MONITOR" else "v-s"
        cat = r.get("category", "?").replace("_", " ").title()
        reason = r.get("reasoning", "")
        count = r.get("competitors_count", "")
        effort = r.get("effort", "")
        html_parts.append(f'<div class="rc"><div class="v {vc}">{e(v)}</div><div class="c">{e(cat)}</div><div class="r">{e(reason)}</div>')
        if count or effort:
            html_parts.append(f'<div class="m">{e(count)}{"&nbsp;•&nbsp;" + e(effort) if effort else ""}</div>')
        html_parts.append('</div>')
    html_parts.append('</div>')

# Content Gaps
if gaps:
    html_parts.append('<div class="sh">Content Gaps</div>')
    html_parts.append('<div class="gl">')
    for g in gaps:
        if not isinstance(g, dict):
            continue
        topic = g.get("topic_title", g.get("topic", g.get("title", str(g)[:80])))
        gtype = g.get("type", g.get("post_type", ""))
        html_parts.append(f'<div class="gi"><span class="t">{e(topic)}</span>')
        if gtype:
            html_parts.append(f'<span class="tp">{e(gtype)}</span>')
        html_parts.append('</div>')
    html_parts.append('</div>')

# Competitor Profiles
html_parts.append('<div class="sh">Competitor Profiles</div>')
for name, content in md_profiles.items():
    display = name.replace("_", " ").title()
    threat = ""
    for c in competitors_json:
        if c.get("name") == name:
            threat = c.get("metadata", {}).get("threat_level", "")
    badge = f'<span class="badge b-{threat[0] if threat else "l"}">{e(threat)}</span>' if threat else ""
    profile_html = md_to_html(content[:4000])
    html_parts.append(f'''<div class="cc" onclick="this.classList.toggle('open')">
<div class="ch"><h3>{e(display)}</h3>{badge}<span class="arr">▼</span></div>
<div class="cb">{profile_html}</div>
</div>''')

# Close
html_parts.append('</div></body></html>')

# Write
output = "\n".join(html_parts)
with open("output/dashboard.html", "w", encoding="utf-8") as f:
    f.write(output)

print(f"Generated: output/dashboard.html ({len(output):,} bytes)")
