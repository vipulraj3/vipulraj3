"""Refreshes the profile README: header, stats card and recent activity.

Runs in GitHub Actions with the built-in GITHUB_TOKEN. Standard library only.
Edit ROLES, TAGLINE or STATUS below to change the header text.
"""
import base64
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path

USER = os.environ.get("PROFILE_USER", "vipulraj3")
NAME = "Vipul Raj"
ROLES = [
    "Salesforce Developer",
    "Salesforce Certified Administrator",
    "Apex & LWC Developer",
    "CRM Automation Builder",
]
TAGLINE = "Building Salesforce apps with Apex, LWC and Flows"
STATUS = "Open to Salesforce roles"  # set to "" to hide the badge
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
MAX_REPOS = 4

THEMES = {
    "light": dict(bg="#ffffff", line="#d1d9e0", text="#1f2328", muted="#59636e", accent="#0176d3", soft="#eaf5fe", ok="#1a7f37"),
    "dark": dict(bg="#0d1117", line="#3d444d", text="#f0f6fc", muted="#9198a1", accent="#57a3fd", soft="#12263f", ok="#3fb950"),
}
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"

QUERY = """
query($login: String!) {
  user(login: $login) {
    avatarUrl(size: 320)
    contributionsCollection { contributionCalendar { totalContributions } }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes {
        name url
        primaryLanguage { name }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
        defaultBranchRef { target { ... on Commit { messageHeadline committedDate url } } }
      }
    }
  }
}"""


def fetch_user():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": USER},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise SystemExit(f"GitHub API error: {payload['errors']}")
    return payload["data"]["user"]


def fetch_avatar(url):
    """Return the profile photo as a data URI, because SVGs in a README cannot load other images."""
    with urllib.request.urlopen(url, timeout=30) as response:
        kind = response.headers.get_content_type()
        return f"data:{kind};base64,{base64.b64encode(response.read()).decode()}"


def typing(theme):
    """Type, hold and delete each role in a loop."""
    char, x, y = 13.2, 292, 130
    slot, type_s, delete_s = 4.0, 1.4, 0.6
    total = slot * len(ROLES)
    out = []
    cursor = []
    for i, role in enumerate(ROLES):
        n, start = len(role), i * slot
        frames = [(start + type_s * k / n, k) for k in range(n + 1)]
        frames += [(start + slot - delete_s + delete_s * k / n * 0.95, n - k) for k in range(1, n + 1)]
        cursor += frames
        if start > 0:
            frames = [(0, 0)] + frames
        times = ";".join(f"{t / total:.5f}" for t, _ in frames)
        widths = ";".join(f"{k * char:.1f}" for _, k in frames)
        out.append(
            f'<clipPath id="r{i}"><rect x="{x}" y="{y - 26}" height="36" width="0">'
            f'<animate attributeName="width" calcMode="discrete" dur="{total}s" repeatCount="indefinite" '
            f'keyTimes="{times}" values="{widths}"/></rect></clipPath>'
            f'<text clip-path="url(#r{i})" x="{x}" y="{y}" class="role" '
            f'textLength="{n * char:.1f}" lengthAdjust="spacingAndGlyphs">{escape(role)}</text>'
        )
    times = ";".join(f"{t / total:.5f}" for t, _ in cursor)
    xs = ";".join(f"{x + 3 + k * char:.1f}" for _, k in cursor)
    out.append(
        f'<rect y="{y - 19}" x="{x + 3}" width="2.5" height="24" fill="{theme["accent"]}">'
        f'<animate attributeName="x" calcMode="discrete" dur="{total}s" repeatCount="indefinite" '
        f'keyTimes="{times}" values="{xs}"/></rect>'
    )
    return "".join(out)


def status_pill(theme):
    if not STATUS:
        return ""
    width = 46 + len(STATUS) * 8.4
    return (
        f'<rect x="292" y="194" width="{width:.0f}" height="32" rx="16" fill="{theme["soft"]}"/>'
        f'<circle class="moving" cx="311" cy="210" r="5" fill="none" stroke="{theme["ok"]}" stroke-width="2">'
        f'<animate attributeName="r" values="5;11" dur="1.8s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values=".7;0" dur="1.8s" repeatCount="indefinite"/></circle>'
        f'<circle cx="311" cy="210" r="5" fill="{theme["ok"]}"/>'
        f'<text x="326" y="215" font-size="15" font-weight="600" fill="{theme["text"]}">{escape(STATUS)}</text>'
    )


def header_svg(theme, avatar):
    if avatar:
        photo = (f'<clipPath id="face"><circle cx="146" cy="130" r="88"/></clipPath>'
                 f'<image href="{avatar}" x="58" y="42" width="176" height="176" '
                 f'preserveAspectRatio="xMidYMid slice" clip-path="url(#face)"/>')
    else:
        photo = (f'<circle cx="146" cy="130" r="88" fill="{theme["soft"]}"/>'
                 f'<text x="146" y="151" text-anchor="middle" font-size="60" font-weight="700" '
                 f'fill="{theme["accent"]}">VR</text>')
    ring = 2 * 3.14159 * 97
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="260" viewBox="0 0 860 260" role="img" aria-label="{escape(NAME)}, Salesforce Developer" font-family="{SANS}">
<style>
.role{{font:500 22px {MONO};fill:{theme["accent"]}}}
.still{{display:none}}
@media (prefers-reduced-motion:reduce){{.moving{{display:none}}.still{{display:inline}}}}
</style>
<rect x=".5" y=".5" width="859" height="259" rx="14" fill="{theme["bg"]}" stroke="{theme["line"]}"/>
{photo}
<circle cx="146" cy="130" r="97" fill="none" stroke="{theme["line"]}" stroke-width="3"/>
<circle class="moving" cx="146" cy="130" r="97" fill="none" stroke="{theme["accent"]}" stroke-width="3" stroke-linecap="round" stroke-dasharray="{ring * .28:.0f} {ring * .72:.0f}"><animateTransform attributeName="transform" type="rotate" from="0 146 130" to="360 146 130" dur="9s" repeatCount="indefinite"/></circle>
<text x="290" y="88" font-size="46" font-weight="700" fill="{theme["text"]}">{escape(NAME)}</text>
<g class="moving">{typing(theme)}</g>
<text class="role still" x="292" y="130">{escape(ROLES[0])}</text>
<text x="292" y="168" font-size="20" fill="{theme["muted"]}">{escape(TAGLINE)}</text>
{status_pill(theme)}
</svg>
"""


def stats_svg(theme, tiles, languages):
    parts = []
    for i, (value, label) in enumerate(tiles):
        x = 36 + i * 270
        parts.append(f'<text x="{x}" y="66" font-size="38" font-weight="700" fill="{theme["text"]}">{value}</text>'
                     f'<text x="{x}" y="92" font-size="15" fill="{theme["muted"]}">{escape(label)}</text>')
    parts.append(f'<line x1="36" x2="824" y1="118" y2="118" stroke="{theme["line"]}"/>')
    if languages:
        total = sum(size for _, _, size in languages)
        x = 36.0
        parts.append('<clipPath id="bar"><rect x="36" y="142" width="788" height="12" rx="6"/></clipPath><g clip-path="url(#bar)">')
        for name, color, size in languages:
            width = 788 * size / total
            parts.append(f'<rect x="{x:.1f}" y="142" width="{max(width - 2, 1):.1f}" height="12" fill="{color}"/>')
            x += width
        parts.append("</g>")
        for i, (name, color, size) in enumerate(languages):
            x, y = 36 + (i % 3) * 270, 186 + (i // 3) * 28
            parts.append(f'<circle cx="{x + 6}" cy="{y - 5}" r="6" fill="{color}"/>'
                         f'<text x="{x + 20}" y="{y}" font-size="15" fill="{theme["text"]}">{escape(name)} '
                         f'<tspan fill="{theme["muted"]}">{100 * size / total:.1f}%</tspan></text>')
    else:
        parts.append(f'<text x="36" y="172" font-size="15" fill="{theme["muted"]}">Language breakdown appears after the first workflow run.</text>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="240" viewBox="0 0 860 240" role="img" aria-label="GitHub stats for {escape(NAME)}" font-family="{SANS}">
<rect x=".5" y=".5" width="859" height="239" rx="14" fill="{theme["bg"]}" stroke="{theme["line"]}"/>
{"".join(parts)}
</svg>
"""


def top_languages(repos):
    totals = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            color, size = totals.get(name, (edge["node"]["color"] or "#8b949e", 0))
            totals[name] = (color, size + edge["size"])
    ranked = sorted(((n, c, s) for n, (c, s) in totals.items()), key=lambda item: -item[2])
    if len(ranked) > 6:
        ranked = ranked[:5] + [("Other", "#8b949e", sum(s for _, _, s in ranked[5:]))]
    return ranked


def md(text):
    """Escape commit titles so they always show as plain text."""
    text = text if len(text) <= 70 else text[:67].rstrip() + "..."
    text = re.sub(r"([\\`*_\[\]|~#])", r"\\\1", escape(text, quote=False))
    return text.replace("@", "@\u200b")


def activity(repos):
    rows = ["| Project | Latest commit | Date |", "| :-- | :-- | :-- |"]
    for repo in repos:
        commit = (repo["defaultBranchRef"] or {}).get("target")
        if not commit or len(rows) >= MAX_REPOS + 2:
            continue
        if "initial commit" not in commit["messageHeadline"].lower():
            day = datetime.fromisoformat(commit["committedDate"].replace("Z", "+00:00"))
            rows.append(f'| [**{repo["name"]}**]({repo["url"]}) | {md(commit["messageHeadline"])} | {day:%d %b %Y} |')
    if len(rows) == 2:
        return "_New commits will show up here._"
    return "\n".join(rows)


def replace_section(text, name, body):
    pattern = re.compile(rf"(<!-- {name}:START -->).*?(<!-- {name}:END -->)", re.S)
    if not pattern.search(text):
        raise SystemExit(f"README.md is missing the {name} markers")
    return pattern.sub(lambda m: f"{m[1]}\n{body}\n{m[2]}", text)


def render(user, avatar, today=None):
    repos = [r for r in user["repositories"]["nodes"] if r["name"].lower() != USER.lower()]
    main_languages = {r["primaryLanguage"]["name"] for r in repos if r["primaryLanguage"]}
    tiles = [
        (user["contributionsCollection"]["contributionCalendar"]["totalContributions"], "contributions, last year"),
        (len(repos), "original repositories"),
        (len(main_languages), "main languages"),
    ]
    ASSETS.mkdir(exist_ok=True)
    for name, theme in THEMES.items():
        (ASSETS / f"header-{name}.svg").write_text(header_svg(theme, avatar), encoding="utf-8")
        (ASSETS / f"stats-{name}.svg").write_text(stats_svg(theme, tiles, top_languages(repos)), encoding="utf-8")
    readme = ROOT / "README.md"
    text = replace_section(readme.read_text(encoding="utf-8"), "ACTIVITY", activity(repos))
    today = today or datetime.now(timezone.utc)
    stamp = f"<sub>Updated automatically by GitHub Actions. Last refresh: {today:%d %b %Y}.</sub>"
    text = replace_section(text, "UPDATED", stamp)
    readme.write_text(text, encoding="utf-8")


def main():
    user = fetch_user()
    render(user, fetch_avatar(user["avatarUrl"]))
    print(f"Updated on {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC")


if __name__ == "__main__":
    main()
