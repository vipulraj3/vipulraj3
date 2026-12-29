"""Refreshes the profile README: record header, buttons, git branch path and contribution blueprint.

Runs in GitHub Actions with the built-in GITHUB_TOKEN. Standard library only.
Edit the values under NAME below to change the header text.
"""
import base64
import json
import os
import re
import urllib.request
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

USER = os.environ.get("PROFILE_USER", "vipulraj3")
NAME = "Vipul Raj"
ROLE = "Salesforce Developer"
STATUS = "Open to Salesforce roles"  # set to "" to hide the badge
FIELDS = [
    ("Certification", "Administrator (ADM 201)"),
    ("Builds with", "Apex, LWC, Flows"),
    ("Flagship project", "JAMS"),
    ("Location", "India"),
]
# (label, state) where state is "done" or "current"
PATH = [
    ("BTech, Computer Science", "done"),
    ("Certified Administrator", "done"),
    ("Platform Developer I, in progress", "current"),
]
# Friendly names for repositories, used in the branch graphic and its links
DISPLAY = {"JobPipeline": "JAMS"}
JAMS_FACTS = [("4", "job APIs connected"), ("5", "scheduled Apex jobs"), ("75%", "minimum test coverage")]
JAMS_FLOW = ["Job APIs", "Daily search", "Resume match", "Pipeline", "Follow-ups", "Interviews"]
BUTTONS = {"linkedin": "LinkedIn", "trailblazer": "Trailblazer", "portfolio": "Portfolio", "email": "Email me"}
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
MAX_REPOS = 3
MAX_DOTS = 6
MAX_DAYS = 8

THEMES = {
    "light": dict(page="#eef4ff", panel="#ffffff", line="#c9d7ee", text="#032d60", muted="#4b5a70", accent="#0176d3",
                  nav="#032d60", navtext="#ffffff", done="#2e844a", current="#0176d3", ok="#2e844a", soft="#e6f5ea",
                  branches=["#2e844a", "#0176d3", "#9050e9"],
                  blue="#063a73", bluegrid="#0e4a86"),
    "dark": dict(page="#0d1117", panel="#151b23", line="#3d444d", text="#f0f6fc", muted="#a3adb8", accent="#57a3fd",
                 nav="#032d60", navtext="#ffffff", done="#2e844a", current="#0176d3", ok="#45c65a", soft="#12301c",
                 branches=["#45c65a", "#57a3fd", "#b78def"],
                 blue="#041f40", bluegrid="#0a3059"),
}
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]

QUERY = """
query($login: String!, $since: GitTimestamp!) {
  user(login: $login) {
    avatarUrl(size: 320)
    contributionsCollection { contributionCalendar {
      totalContributions
      weeks { contributionDays { date weekday contributionLevel } }
    } }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes {
        name url
        defaultBranchRef { target { ... on Commit {
          messageHeadline committedDate
          history(since: $since) { totalCount }
        } } }
      }
    }
  }
}"""


def fetch_user():
    since = (datetime.now(timezone.utc) - timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER, "since": since}}).encode(),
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


def svg(width, height, label, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
            f'role="img" aria-label="{escape(label)}" font-family="{SANS}">\n'
            "<style>@media (prefers-reduced-motion:reduce){.moving{display:none}}</style>\n"
            f"{body}\n</svg>\n")


def clip(text, limit):
    return text if len(text) <= limit else text[:limit - 3].rstrip() + "..."


def status_pill(theme):
    if not STATUS:
        return ""
    width = 44 + len(STATUS) * 7.9
    x = 828 - width
    return (
        f'<rect x="{x:.0f}" y="82" width="{width:.0f}" height="34" rx="17" fill="{theme["soft"]}"/>'
        f'<circle class="moving" cx="{x + 19:.0f}" cy="99" r="5" fill="none" stroke="{theme["ok"]}" stroke-width="2">'
        f'<animate attributeName="r" values="5;11" dur="1.8s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values=".7;0" dur="1.8s" repeatCount="indefinite"/></circle>'
        f'<circle cx="{x + 19:.0f}" cy="99" r="5" fill="{theme["ok"]}"/>'
        f'<text x="{x + 33:.0f}" y="104" font-size="15" font-weight="600" fill="{theme["text"]}">{escape(STATUS)}</text>'
    )


def path_svg(theme):
    """The Lightning path: one chevron per milestone."""
    out, left, right, top, height, tip, gap = [], 16, 844, 234, 44, 14, 5
    step = (right - left) / len(PATH)
    for i, (label, state) in enumerate(PATH):
        x0, x1 = left + i * step, left + (i + 1) * step - gap
        first, last = i == 0, i == len(PATH) - 1
        nose = f"L{x1 + tip:.1f} {top + height / 2}" if not last else ""
        end = right if last else x1
        notch = f"L{x0 + tip:.1f} {top + height / 2}" if not first else ""
        out.append(f'<path d="M{x0:.1f} {top}H{end:.1f}{nose}L{end:.1f} {top + height}H{x0:.1f}{notch}Z" fill="{theme[state]}"/>')
        middle, half = (x0 + end) / 2 + tip / 2, len(label) * 4
        if state == "done":
            out.append(f'<path d="M{middle - half - 14:.1f} {top + 22}l5 5l9 -10" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>')
        out.append(f'<text x="{middle + (10 if state == "done" else 0):.1f}" y="{top + 27}" text-anchor="middle" font-size="14.5" font-weight="600" fill="#fff">{escape(label)}</text>')
    return "".join(out)


def header_svg(theme, avatar):
    if avatar:
        photo = (f'<clipPath id="face"><rect x="34" y="66" width="76" height="76" rx="10"/></clipPath>'
                 f'<image href="{avatar}" x="34" y="66" width="76" height="76" '
                 f'preserveAspectRatio="xMidYMid slice" clip-path="url(#face)"/>')
    else:
        photo = (f'<rect x="34" y="66" width="76" height="76" rx="10" fill="{theme["accent"]}"/>'
                 '<text x="72" y="114" text-anchor="middle" font-size="28" font-weight="700" fill="#fff">VR</text>')
    dots = "".join(f'<circle cx="{26 + c * 7}" cy="{16 + r * 7}" r="2.2" fill="#90d0fe"/>' for r in range(3) for c in range(3))
    fields = "".join(
        f'<text x="{x}" y="177" font-size="13" fill="{theme["muted"]}">{escape(k)}</text>'
        f'<text x="{x}" y="201" font-size="16" font-weight="600" fill="{theme["text"]}">{escape(v)}</text>'
        for x, (k, v) in zip((34, 290, 500, 700), FIELDS))
    body = f"""<clipPath id="card"><rect width="860" height="294" rx="12"/></clipPath>
<g clip-path="url(#card)"><rect width="860" height="294" fill="{theme["page"]}"/><rect width="860" height="46" fill="{theme["nav"]}"/></g>
<rect x=".5" y=".5" width="859" height="293" rx="12" fill="none" stroke="{theme["line"]}"/>
{dots}<text x="58" y="29" font-size="16" font-weight="600" fill="{theme["navtext"]}">Developer Workspace</text>
<rect x="16.5" y="56.5" width="827" height="162" rx="8" fill="{theme["panel"]}" stroke="{theme["line"]}"/>
{photo}
<text x="128" y="88" font-size="15" fill="{theme["muted"]}">{escape(ROLE)}</text>
<text x="127" y="125" font-size="35" font-weight="700" fill="{theme["text"]}">{escape(NAME)}</text>
{status_pill(theme)}
<path d="M17 153H843" stroke="{theme["line"]}"/>
{fields}
{path_svg(theme)}"""
    return svg(860, 294, f"{NAME}, {ROLE}. {STATUS}. " + ". ".join(p for p, _ in PATH), body)


def button_svg(theme, label, primary):
    width = 34 + len(label) * 9
    fill, ink, edge = ("#0176d3", "#ffffff", "#0176d3") if primary else (theme["panel"], theme["accent"], theme["line"])
    body = (f'<rect x=".5" y=".5" width="{width - 1}" height="37" rx="6" fill="{fill}" stroke="{edge}"/>'
            f'<text x="{width / 2}" y="24.5" text-anchor="middle" font-size="15" font-weight="600" fill="{ink}">{escape(label)}</text>')
    return svg(width, 38, label, body)


def when(commit):
    return datetime.fromisoformat(commit["committedDate"].replace("Z", "+00:00"))


def recent_repos(repos):
    """Newest repositories with commits in the last year, oldest first."""
    found = []
    for repo in repos:
        commit = (repo["defaultBranchRef"] or {}).get("target")
        if commit and commit["history"]["totalCount"] and "initial commit" not in commit["messageHeadline"].lower():
            found.append((repo, commit))
    found.sort(key=lambda pair: when(pair[1]), reverse=True)
    return found[:MAX_REPOS][::-1]


def branches_svg(theme, recent):
    top, main, left, right = 104, 194, 34, 826
    out = [f'<rect x=".5" y=".5" width="859" height="231" rx="12" fill="{theme["panel"]}" stroke="{theme["line"]}"/>',
           f'<path d="M{left} {main}H{right}" stroke="{theme["text"]}" stroke-width="4" stroke-linecap="round"/>',
           f'<text x="{left}" y="{main + 24}" font-size="13" fill="{theme["muted"]}">main</text>']
    if not recent:
        out.append(f'<text x="430" y="110" text-anchor="middle" font-size="16" fill="{theme["muted"]}">New commits will show up here.</text>')
    step = (right - left) / max(len(recent), 1)
    for i, (repo, commit) in enumerate(recent):
        color = theme["branches"][i % 3]
        a, b = left + i * step + 24, left + (i + 1) * step - 24
        count = commit["history"]["totalCount"]
        middle = (a + b) / 2
        d = f"M{a:.0f} {main}C{a + 34:.0f} {main} {a + 22:.0f} {top} {a + 58:.0f} {top}H{b - 58:.0f}C{b - 22:.0f} {top} {b - 34:.0f} {main} {b:.0f} {main}"
        out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="4"/>')
        out.append(f'<circle class="moving" r="5" fill="{color}" opacity="0"><set attributeName="opacity" to="1" begin="{i * 1.5}s"/><animateMotion dur="6s" begin="{i * 1.5}s" repeatCount="indefinite" path="{d}"/></circle>')
        shown = min(count, MAX_DOTS)
        lo, hi = a + 70, b - 70
        for n in range(shown):
            x = middle if shown == 1 else lo + (hi - lo) * n / (shown - 1)
            newest = n == shown - 1
            out.append(f'<circle cx="{x:.1f}" cy="{top}" r="{9 if newest else 7}" fill="{color if newest else theme["panel"]}" stroke="{color}" stroke-width="3"/>')
        for x in (a, b):
            out.append(f'<circle cx="{x:.0f}" cy="{main}" r="7" fill="{theme["text"]}" stroke="{theme["panel"]}" stroke-width="2"/>')
        noun = "commit" if count == 1 else "commits"
        out.append(f'<text x="{middle:.0f}" y="38" text-anchor="middle" font-size="19" font-weight="700" fill="{theme["text"]}">{escape(clip(DISPLAY.get(repo["name"], repo["name"]), int(step / 11)))}</text>')
        out.append(f'<text x="{middle:.0f}" y="62" text-anchor="middle" font-size="14" fill="{theme["muted"]}">{count} {noun} this year, latest {when(commit):%d %b %Y}</text>')
        out.append(f'<text x="{middle:.0f}" y="142" text-anchor="middle" font-size="14" fill="{theme["text"]}">{escape(clip(commit["messageHeadline"], int((step - 150) / 7.2)))}</text>')
    label = "Recent work: " + "; ".join(f'{DISPLAY.get(r["name"], r["name"])}, {c["history"]["totalCount"]} commits' for r, c in recent)
    return svg(860, 232, label, "\n".join(out))


def jams_svg(theme):
    """Project card for JAMS: title, three facts and the flow from job API to interview."""
    out = [f'<rect x=".5" y=".5" width="859" height="249" rx="12" fill="{theme["panel"]}" stroke="{theme["line"]}"/>',
           '<rect x="24" y="24" width="52" height="52" rx="10" fill="#0176d3"/>',
           '<path d="M38 43h24v20h-24zM45 43v-5h10v5M38 52h24" fill="none" stroke="#fff" stroke-width="2.5" stroke-linejoin="round"/>',
           f'<text x="92" y="42" font-size="14" fill="{theme["muted"]}">Flagship Salesforce app</text>',
           f'<text x="91" y="72" font-size="28" font-weight="700" fill="{theme["text"]}">JAMS</text>',
           f'<text x="184" y="71" font-size="17" fill="{theme["muted"]}">Job Application Management System</text>',
           '<rect x="712" y="31" width="124" height="38" rx="6" fill="#0176d3"/>',
           '<text x="774" y="55" text-anchor="middle" font-size="15" font-weight="600" fill="#fff">View code</text>',
           f'<path d="M1 96H859" stroke="{theme["line"]}"/>']
    for i, (value, label) in enumerate(JAMS_FACTS):
        x = 24 + i * 280
        gap = 10 + sum(32 if c == "%" else 21 for c in value)
        out.append(f'<text x="{x}" y="142" font-size="32" font-weight="700" fill="{theme["accent"]}">{value}</text>'
                   f'<text x="{x + gap}" y="140" font-size="15" fill="{theme["text"]}">{escape(label)}</text>')
    width, pitch = 116, 139.2
    for i, label in enumerate(JAMS_FLOW):
        x = 24 + i * pitch
        out.append(f'<rect x="{x:.1f}" y="174" width="{width}" height="48" rx="8" fill="{theme["page"]}" stroke="{theme["line"]}"/>'
                   f'<text x="{x + width / 2:.1f}" y="203" text-anchor="middle" font-size="14.5" font-weight="600" fill="{theme["text"]}">{escape(label)}</text>')
        if i < len(JAMS_FLOW) - 1:
            out.append(f'<path d="M{x + width + 4:.1f} 198h14m-5 -5l5 5l-5 5" fill="none" stroke="{theme["accent"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
    return svg(860, 250, "JAMS, Job Application Management System: " + " to ".join(JAMS_FLOW), "\n".join(out))


def blueprint_svg(theme, calendar):
    """Each of the latest active days adds one connected object; busier days add more fields."""
    days = [d for week in calendar["weeks"] for d in week["contributionDays"] if d["contributionLevel"] != "NONE"]
    days = sorted(days, key=lambda d: d["date"])[-MAX_DAYS:]
    wide, cycle = 140, 14

    def slot(i):
        return (24 + i * 168, 66) if i < 5 else (24 + (9 - i) * 168, 194)

    def link(i):
        (x, y), (nx, ny) = slot(i), slot(i + 1)
        if i < 4:
            return f"M{x + wide} {y + 14}H{nx}"
        if i == 4:
            return f"M{x + wide / 2:.0f} {y + 14}V{ny}"
        return f"M{x} {y + 14}H{nx + wide}"

    css, lines, boxes = [], [], []
    for i, day in enumerate(days):
        start = 2 + i * 8
        css.append(f"@keyframes b{i}{{0%,{start}%{{opacity:0;transform:translateY(-12px)}}{start + 4}%,95%{{opacity:1;transform:none}}100%{{opacity:0;transform:none}}}}"
                   f"@keyframes l{i}{{0%,{start + 4}%{{stroke-dashoffset:1}}{start + 8}%,95%{{stroke-dashoffset:0;opacity:1}}100%{{stroke-dashoffset:0;opacity:0}}}}"
                   f".b{i}{{animation:b{i} {cycle}s ease-out -10s infinite}}.l{i}{{animation:l{i} {cycle}s linear -10s infinite}}")
        lines.append(f'<path class="l{i}" pathLength="1" stroke-dasharray="1" d="{link(i)}" fill="none" stroke="#ffc857" stroke-width="2.5"/>')
        x, y = slot(i)
        rows = LEVELS.index(day["contributionLevel"])
        fields = "".join(f'<rect x="{x + 12}" y="{y + 40 + k * 14}" width="{(68, 52, 78, 60)[k]}" height="6" rx="2" fill="#7fb4e8"/>'
                         f'<circle cx="{x + 124}" cy="{y + 43 + k * 14}" r="3" fill="#45c65a"/>' for k in range(rows))
        head = "#1b96ff" if rows == 4 else "#0176d3"
        date = datetime.fromisoformat(day["date"])
        boxes.append(f'<g class="b{i}"><rect x="{x}" y="{y}" width="{wide}" height="{36 + rows * 14}" rx="6" fill="#0a4a8c" stroke="#90d0fe" stroke-width="1.2"/>'
                     f'<path d="M{x} {y + 29}V{y + 6}a6 6 0 0 1 6 -6h{wide - 12}a6 6 0 0 1 6 6V{y + 29}Z" fill="{head}"/>'
                     f'<text x="{x + 12}" y="{y + 20}" font-size="15" font-weight="600" fill="#fff">{date.day} {date:%b}</text>{fields}</g>')
    x, y = slot(len(days))
    total = calendar["totalContributions"]
    body = f"""<style>@media (prefers-reduced-motion:no-preference){{{"".join(css)}@keyframes next{{50%{{opacity:.4}}}}.next{{animation:next 1.8s ease-in-out infinite}}}}</style>
<defs><pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="{theme["bluegrid"]}" stroke-width=".7"/></pattern></defs>
<rect width="860" height="310" rx="12" fill="{theme["blue"]}"/><rect width="860" height="310" rx="12" fill="url(#grid)"/><rect x=".5" y=".5" width="859" height="309" rx="12" fill="none" stroke="{theme["line"]}"/>
<text x="24" y="40" font-size="19" font-weight="700" fill="#fff">System under construction</text>
<text x="836" y="40" text-anchor="end" font-size="14" fill="#b9e0ff">Every active day adds an object</text>
{"".join(lines)}
{"".join(boxes)}
<g class="next"><rect x="{x}" y="{y}" width="{wide}" height="64" rx="6" fill="none" stroke="#ffc857" stroke-width="1.8" stroke-dasharray="6 5"/><text x="{x + wide / 2:.0f}" y="{y + 37}" text-anchor="middle" font-size="15" font-weight="600" fill="#ffc857">Next commit</text></g>
<text x="24" y="232" font-size="40" font-weight="700" fill="#fff">{total}</text><text x="24" y="256" font-size="14" fill="#b9e0ff">contributions</text><text x="24" y="275" font-size="14" fill="#b9e0ff">in the last year</text>"""
    return svg(860, 310, f"{total} contributions in the last year. Latest active days drawn as connected objects in a blueprint", body)


def md(text):
    """Escape commit titles so they always show as plain text."""
    text = text if len(text) <= 70 else text[:67].rstrip() + "..."
    text = re.sub(r"([\\`*_\[\]|~#])", r"\\\1", escape(text, quote=False))
    return text.replace("@", "@\u200b")


def activity(recent):
    """Clickable links for the branch graphic, because links inside an image do not work."""
    if not recent:
        return "_New commits will show up here._"
    return "\n".join(f'- [**{DISPLAY.get(r["name"], r["name"])}**]({r["url"]}): {md(c["messageHeadline"])}' for r, c in reversed(recent))


def replace_section(text, name, body):
    pattern = re.compile(rf"(<!-- {name}:START -->).*?(<!-- {name}:END -->)", re.S)
    if not pattern.search(text):
        raise SystemExit(f"README.md is missing the {name} markers")
    return pattern.sub(lambda m: f"{m[1]}\n{body}\n{m[2]}", text)


def render(user, avatar, today=None):
    repos = [r for r in user["repositories"]["nodes"] if r["name"].lower() != USER.lower()]
    recent = recent_repos(repos)
    calendar = user["contributionsCollection"]["contributionCalendar"]
    ASSETS.mkdir(exist_ok=True)
    for name, theme in THEMES.items():
        files = {"header": header_svg(theme, avatar), "jams": jams_svg(theme), "branches": branches_svg(theme, recent), "blueprint": blueprint_svg(theme, calendar)}
        for key, label in BUTTONS.items():
            files[f"button-{key}"] = button_svg(theme, label, key == "email")
        for key, content in files.items():
            (ASSETS / f"{key}-{name}.svg").write_text(content, encoding="utf-8")
    readme = ROOT / "README.md"
    text = replace_section(readme.read_text(encoding="utf-8"), "ACTIVITY", activity(recent))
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
