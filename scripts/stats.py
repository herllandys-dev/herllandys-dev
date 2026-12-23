"""Draws assets/activity.svg from the GitHub API. Run daily by .github/workflows/activity.yml."""
import base64, json, os, sys, urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGIN = "herllandys-dev"
YELLOW, CYAN, BG, LINE, TEXT, MUTED = "#FFE600", "#22D3EE", "#0B0B0F", "#2A2A35", "#F5F5F7", "#A6A6B3"
QUERY = """query($login:String!){user(login:$login){
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{languages(first:10){edges{size node{name}}}}}
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "activity-card"},
    )
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if data.get("errors"):
        sys.exit(json.dumps(data["errors"]))
    return data["data"]["user"]


def streaks(days):
    best = run = 0
    for n in days:
        run = run + 1 if n else 0
        best = max(best, run)
    if days and not days[-1]:  # today may still be empty without breaking the streak
        days = days[:-1]
    current = 0
    for n in reversed(days):
        if not n:
            break
        current += 1
    return current, best


def font(name, file, weight):
    b64 = base64.b64encode((ROOT / "scripts/fonts" / file).read_bytes()).decode()
    return f"@font-face{{font-family:{name};font-weight:{weight};src:url(data:font/woff2;base64,{b64})}}"


def text(x, y, size, s, fill=TEXT, display=False, anchor="start"):
    fam, w = ("Orbitron", 700) if display else ("Rajdhani", 600)
    return f'<text x="{x}" y="{y}" font-family="{fam},sans-serif" font-weight="{w}" font-size="{size}" fill="{fill}" text-anchor="{anchor}">{escape(str(s))}</text>'


def cut(x, y, w, h, c):
    return f"M{x},{y}H{x+w-c}L{x+w},{y+c}V{y+h}H{x+c}L{x},{y+h-c}Z"


def draw(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]
    current, best = streaks([n for w in weeks for n in w])
    langs = {}
    for repo in user["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:4]

    o = f'<path d="{cut(1,1,878,338,28)}" fill="{BG}" stroke="{LINE}" stroke-width="2"/>'
    for i, (n, label) in enumerate([(cal["totalContributions"], "contributions, last year"), (current, "days, current streak"), (best, "days, longest streak")]):
        x = 36 + i * 185
        o += text(x, 72, 38, n, YELLOW if i == 0 else TEXT, True) + text(x, 98, 17, label, MUTED)
    sums = [sum(w) for w in weeks][-53:]
    peak = max(sums + [1])
    for i, n in enumerate(sums):
        h = max(3, round(n / peak * 150, 1))
        o += f'<rect x="{36 + i * 9.6:.1f}" y="{290 - h}" width="6.6" height="{h}" fill="{YELLOW if n else LINE}"/>'
    o += text(36, 316, 17, "Contributions per week", MUTED)
    o += f'<path d="M582 36V304" stroke="{LINE}" stroke-width="2"/>'
    o += text(612, 58, 19, "Languages in public repos", YELLOW)
    for i, (name, size) in enumerate(top):
        y, pct = 92 + i * 56, size / total * 100
        o += text(612, y, 18, name) + text(844, y, 18, f"{pct:.1f}%", MUTED, anchor="end")
        o += f'<rect x="612" y="{y+10}" width="232" height="8" fill="{LINE}"/><rect x="612" y="{y+10}" width="{max(3, 2.32*pct):.1f}" height="8" fill="{CYAN}"/>'
    css = font("Orbitron", "orbitron-700.woff2", 700) + font("Rajdhani", "rajdhani-600.woff2", 600)
    label = f'{cal["totalContributions"]} contributions in the last year, current streak {current} days'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 340" width="880" height="340" role="img" aria-label="{label}"><style>{css}</style>{o}</svg>'


if __name__ == "__main__":
    (ROOT / "assets/activity.svg").write_text(draw(fetch()), encoding="utf-8")
