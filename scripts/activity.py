"""Draw the profile's activity chart (contributions per month) in dark and light.

Runs daily from .github/workflows/activity.yml. Standard library only.
"""
import collections
import datetime
import json
import os
import urllib.request
from html import escape as e

LOGIN = os.environ.get("GH_LOGIN", "brindeshwar")
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Consolas,Menlo,monospace"
THEMES = {
    "dark": dict(bg="#0d1117", bd="#30363d", fg="#e6edf3", sub="#9198a1", line="#ff3b30", point="#ffd60a", peak="#ff9500"),
    "light": dict(bg="#ffffff", bd="#d0d7de", fg="#1f2328", sub="#59636e", line="#ec2a1f", point="#f2b600", peak="#f08200"),
}
QUERY = """query($l:String!){user(login:$l){contributionsCollection{
 totalCommitContributions totalPullRequestContributions totalIssueContributions
 contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"l": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["data"]["user"]["contributionsCollection"]


def draw(d, theme):
    c = THEMES[theme]
    W, H = 840, 260
    cal = d["contributionCalendar"]
    days = [x for w in cal["weeks"] for x in w["contributionDays"]]
    streak = best = 0
    for x in days:
        streak = streak + 1 if x["contributionCount"] else 0
        best = max(best, streak)
    stats = [
        (str(cal["totalContributions"]), "contributions in the last year"),
        (str(d["totalCommitContributions"]), "commits"),
        (str(d["totalPullRequestContributions"]), "pull requests"),
        (str(d["totalIssueContributions"]), "issues"),
        (f"{best} days", "longest streak"),
    ]
    months = collections.OrderedDict()
    for x in days:
        dt = datetime.date.fromisoformat(x["date"])
        months[(dt.year, dt.month)] = months.get((dt.year, dt.month), 0) + x["contributionCount"]
    months = list(months.items())[-12:]
    vals = [v for _, v in months]
    top = max(vals) or 1
    x0, x1, y0, y1 = 48, 560, 214, 70
    pts = [(x0 + i * (x1 - x0) / (len(vals) - 1), y0 - (v / top) * (y0 - y1)) for i, v in enumerate(vals)]
    path = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        mx = (xa + xb) / 2
        path += f" C{mx:.1f} {ya:.1f} {mx:.1f} {yb:.1f} {xb:.1f} {yb:.1f}"
    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{stats[0][0]} contributions in the last year">',
        f'<defs><linearGradient id="ar{theme}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c["line"]}" stop-opacity=".35"/><stop offset="1" stop-color="{c["line"]}" stop-opacity="0"/></linearGradient></defs>',
        "<style>.ln{stroke-dasharray:1400;stroke-dashoffset:1400;animation:draw 1.6s ease-out forwards}@keyframes draw{to{stroke-dashoffset:0}}@media (prefers-reduced-motion:reduce){.ln{animation:none;stroke-dashoffset:0}}</style>",
        f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="16" fill="{c["bg"]}" stroke="{c["bd"]}"/>',
        f'<text x="28" y="40" font-family="{SANS}" font-size="18" font-weight="700" fill="{c["fg"]}">Activity</text>',
        f'<text x="104" y="40" font-family="{MONO}" font-size="12" fill="{c["sub"]}">contributions per month</text>',
    ]
    for g in range(4):
        gy = y1 + g * (y0 - y1) / 3
        o.append(f'<line x1="{x0}" y1="{gy:.0f}" x2="{x1}" y2="{gy:.0f}" stroke="{c["bd"]}" stroke-dasharray="2 4"/>')
    o.append(f'<path d="{path} L{x1} {y0} L{x0} {y0} Z" fill="url(#ar{theme})"/>')
    o.append(f'<path class="ln" d="{path}" fill="none" stroke="{c["line"]}" stroke-width="3.5" stroke-linecap="round"/>')
    peak = vals.index(top)
    for i, ((x, y), ((yr, mo), _)) in enumerate(zip(pts, months)):
        fill = c["peak"] if i == peak else c["point"]
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{5 if i == peak else 3.5}" fill="{fill}" stroke="{c["bg"]}" stroke-width="2"/>')
        o.append(f'<text x="{x:.1f}" y="{y0+22}" font-family="{MONO}" font-size="10.5" fill="{c["sub"]}" text-anchor="middle">{datetime.date(yr, mo, 1).strftime("%b")}</text>')
    px, py = pts[peak]
    o.append(f'<text x="{px:.1f}" y="{py-12:.1f}" font-family="{SANS}" font-size="11" font-weight="600" fill="{c["peak"]}" text-anchor="middle">{top}</text>')
    sx = 620
    o.append(f'<line x1="{sx-24}" y1="60" x2="{sx-24}" y2="{H-30}" stroke="{c["bd"]}"/>')
    for i, (big, lab) in enumerate(stats):
        y = 76 + i * 36
        o.append(f'<text x="{sx}" y="{y}" font-family="{SANS}" font-size="19" font-weight="700" fill="{c["point"] if i == 0 else c["fg"]}">{e(big)}</text>')
        o.append(f'<text x="{sx}" y="{y+15}" font-family="{SANS}" font-size="11.5" fill="{c["sub"]}">{e(lab)}</text>')
    o.append("</svg>")
    return "".join(o)


if __name__ == "__main__":
    data = fetch()
    for t in THEMES:
        with open(f"assets/activity-{t}.svg", "w", encoding="utf-8") as f:
            f.write(draw(data, t))
