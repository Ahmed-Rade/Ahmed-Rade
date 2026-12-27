"""Writes assets/stats.svg from the GitHub GraphQL API. Standard library only."""
import json, os, sys, urllib.request
from datetime import datetime, timezone
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "Ahmed-Rade")
QUERY = """query($login:String!){user(login:$login){
 contributionsCollection{contributionCalendar{totalContributions}}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
  totalCount nodes{languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}}}"""

def fetch():
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": USER})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors") or not data["data"]["user"]:
        sys.exit("GitHub API error: %s" % data.get("errors"))   # keep the last good card
    return data["data"]["user"]

def render(user, today):
    total = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    repos = user["repositories"]
    sizes, colors = {}, {}
    for repo in repos["nodes"]:
        for e in repo["languages"]["edges"]:
            n = e["node"]["name"]
            sizes[n] = sizes.get(n, 0) + e["size"]
            colors[n] = e["node"]["color"] or "#8b5cf6"
    top = sorted(sizes, key=sizes.get, reverse=True)[:5]
    whole = sum(sizes[n] for n in top) or 1
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="640" height="190" viewBox="0 0 640 190" role="img" font-family="Segoe UI,Ubuntu,Arial,sans-serif">',
           '<title>GitHub activity for %s</title><rect width="640" height="190" rx="12" fill="#0b1023"/>' % escape(USER)]
    def text(x, y, s, size=13, fill="#cbd5e1"):
        out.append('<text x="%s" y="%s" font-size="%s" fill="%s">%s</text>' % (x, y, size, fill, escape(str(s))))
    text(28, 52, total, 30, "#f8fafc"); text(28, 74, "contributions, past year")
    text(250, 52, repos["totalCount"], 30, "#f8fafc"); text(250, 74, "public repositories")
    x = 28.0
    for i, n in enumerate(top):
        w = 584 * sizes[n] / whole
        out.append('<rect x="%.1f" y="100" width="%.1f" height="10" fill="%s"/>' % (x, w, colors[n])); x += w
        col, row = i % 3, i // 3
        out.append('<circle cx="%d" cy="%d" r="5" fill="%s"/>' % (33 + col * 195, 130 + row * 22, colors[n]))
        text(44 + col * 195, 134 + row * 22, "%s %.0f%%" % (n, 100 * sizes[n] / whole))
    text(28, 178, "Updated %s. Languages: share of the top %d by code size." % (today, len(top)), 11, "#94a3b8")
    return "".join(out) + "</svg>\n"

if __name__ == "__main__":
    svg = render(fetch(), datetime.now(timezone.utc).strftime("%d %b %Y"))
    with open("assets/stats.svg", "w", encoding="utf-8") as f:
        f.write(svg)
