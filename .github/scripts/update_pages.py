"""Schreibt die Liste aller Web-Seiten (GitHub Pages + Cloudflare) in die README (zwischen den PAGES-Markern)."""
import json, os, re, urllib.request

USER = os.environ.get("GH_USER", "byoernn")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
HERE = os.path.dirname(__file__)
README = os.path.join(HERE, "..", "..", "README.md")


def api(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "pages-list"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def fetch_repos():
    repos, page = [], 1
    while True:
        batch = api(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&page={page}")
        repos += batch
        if len(batch) < 100:
            return repos
        page += 1


def collect(cfg, repos):
    rows, seen = [], set()
    for r in repos:
        if not r.get("has_pages") or r.get("private") or r.get("archived") or r["name"] in cfg.get("exclude", []):
            continue
        extra = cfg.get("repos", {}).get(r["name"], {})
        links = [("GitHub Pages", f"https://{USER}.github.io/{r['name']}/")]
        if extra.get("cloudflare"):
            links.append(("Cloudflare", extra["cloudflare"]))
        rows.append({
            "title": extra.get("title", r["name"]),
            "emoji": extra.get("emoji", "🌐"),
            "text": extra.get("text") or r.get("description") or "",
            "links": links,
            "repo": r["html_url"],
            "pushed": r.get("pushed_at", ""),
        })
        seen.add(r["html_url"].lower())
    for e in cfg.get("extra", []):
        if e.get("repo", "").lower() in seen:
            continue
        rows.append({
            "title": e["title"],
            "emoji": e.get("emoji", "🌐"),
            "text": e.get("text", ""),
            "links": [(e.get("host", "Web"), e["url"])],
            "repo": None if e.get("private") else e.get("repo"),
            "pushed": e.get("pushed", ""),
        })
    return rows


def render(rows):
    lines = ["<table>"]
    for i in range(0, len(rows), 2):
        lines.append("<tr>")
        for x in rows[i:i + 2]:
            main = x["links"][0][1]
            links = " · ".join(f"[▶ {host}]({url})" for host, url in x["links"])
            if x["repo"]:
                links += f" · [Code]({x['repo']})"
            lines.append(
                f'<td width="50%" valign="top">\n\n'
                f'### {x["emoji"]} [{x["title"]}]({main})\n'
                f'{x["text"]}\n\n{links}\n\n</td>'
            )
        lines.append("</tr>")
    lines.append("</table>")
    return "\n".join(lines)


def main():
    cfg = json.load(open(os.path.join(HERE, "pages.json"), encoding="utf-8"))
    rows = collect(cfg, fetch_repos())
    gh = [r for r in rows if r["pushed"]]
    gh.sort(key=lambda x: x["pushed"], reverse=True)
    rows = gh + [r for r in rows if not r["pushed"]]
    block = render(rows)

    text = open(README, encoding="utf-8").read()
    new = re.sub(r"(<!-- PAGES:START -->).*?(<!-- PAGES:END -->)",
                 lambda m: f"{m.group(1)}\n{block}\n{m.group(2)}", text, flags=re.S)
    if new != text:
        open(README, "w", encoding="utf-8").write(new)
        print(f"README aktualisiert: {len(rows)} Seiten")
    else:
        print("Keine Änderung")


if __name__ == "__main__":
    main()
