"""Build the profile stat cards as SVG files from the GitHub GraphQL API.

Usage: GITHUB_TOKEN=... GH_USER=mdnaim346 python .github/scripts/generate_stats.py
Writes generated/stats.svg, generated/languages.svg and generated/contributions.svg.
Only the Python standard library is used, so the workflow needs no install step.
"""
import datetime as dt
import json
import os
import urllib.request
from html import escape
from pathlib import Path

USER = os.environ.get('GH_USER', 'mdnaim346')
TOKEN = os.environ['GITHUB_TOKEN']
OUT = Path(__file__).resolve().parents[2] / 'generated'

BG = '#0b1220'
BORDER = '#1e293b'
TITLE = '#2dd4bf'
TEXT = '#e2e8f0'
MUTED = '#94a3b8'
FONT = "'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif"
HEAT = ['#161f2e', '#0e4d47', '#0f766e', '#14b8a6', '#5eead4']

QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def fetch():
    request = urllib.request.Request(
        'https://api.github.com/graphql',
        data=json.dumps({'query': QUERY, 'variables': {'login': USER}}).encode(),
        headers={'Authorization': f'bearer {TOKEN}', 'Content-Type': 'application/json'},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get('errors'):
        raise SystemExit(f"GitHub API error: {payload['errors']}")
    return payload['data']['user']


def card(width, height, title, body):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">
  <style>
    .title {{ font: 600 18px {FONT}; fill: {TITLE}; }}
    .label {{ font: 400 14px {FONT}; fill: {MUTED}; }}
    .value {{ font: 700 14px {FONT}; fill: {TEXT}; }}
    .big {{ font: 800 30px {FONT}; fill: {TEXT}; }}
    .small {{ font: 400 11px {FONT}; fill: {MUTED}; }}
  </style>
  <rect x="0.5" y="0.5" rx="10" width="{width - 1}" height="{height - 1}" fill="{BG}" stroke="{BORDER}"/>
  <text x="25" y="35" class="title">{escape(title)}</text>
{body}
</svg>
"""


def fmt(number):
    return f'{number:,}'


def stats_svg(user):
    contrib = user['contributionsCollection']
    repos = user['repositories']
    stars = sum(node['stargazerCount'] for node in repos['nodes'])
    rows = [
        ('Commits (last year)', contrib['totalCommitContributions']),
        ('Pull requests', contrib['totalPullRequestContributions']),
        ('Issues', contrib['totalIssueContributions']),
        ('Private contributions', contrib['restrictedContributionsCount']),
        ('Public repositories', repos['totalCount']),
        ('Stars earned', stars),
    ]
    body = []
    for index, (label, value) in enumerate(rows):
        y = 68 + index * 22
        body.append(f'  <circle cx="31" cy="{y - 5}" r="3.5" fill="{TITLE}"/>')
        body.append(f'  <text x="44" y="{y}" class="label">{label}</text>')
        body.append(f'  <text x="290" y="{y}" class="value" text-anchor="end">{fmt(value)}</text>')
    total = contrib['contributionCalendar']['totalContributions']
    body.append(f"""  <g transform="translate(395 112)">
    <circle r="52" fill="none" stroke="{BORDER}" stroke-width="8"/>
    <circle r="52" fill="none" stroke="{TITLE}" stroke-width="8" stroke-linecap="round"
            stroke-dasharray="326.7" stroke-dashoffset="0" transform="rotate(-90)" opacity="0.9"/>
    <text y="8" class="big" text-anchor="middle">{fmt(total)}</text>
    <text y="30" class="small" text-anchor="middle">contributions</text>
  </g>""")
    return card(495, 205, f"{user['name'] or USER}'s GitHub Stats", '\n'.join(body))


def languages_svg(user):
    totals = {}
    colors = {}
    for repo in user['repositories']['nodes']:
        for edge in repo['languages']['edges']:
            name = edge['node']['name']
            totals[name] = totals.get(name, 0) + edge['size']
            colors[name] = edge['node']['color'] or MUTED
    top = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:8]
    grand = sum(size for _name, size in top) or 1
    body = ['  <defs><clipPath id="bar"><rect x="25" y="52" width="445" height="10" rx="5"/></clipPath></defs>',
            '  <g clip-path="url(#bar)">']
    x = 25.0
    for name, size in top:
        width = 445 * size / grand
        body.append(f'    <rect x="{x:.2f}" y="52" width="{width + 0.5:.2f}" height="10" fill="{colors[name]}"/>')
        x += width
    body.append('  </g>')
    for index, (name, size) in enumerate(top):
        col, row = index % 2, index // 2
        cx, cy = 30 + col * 225, 92 + row * 26
        body.append(f'  <circle cx="{cx}" cy="{cy - 4}" r="5" fill="{colors[name]}"/>')
        body.append(f'  <text x="{cx + 12}" y="{cy}" class="value">{escape(name)}</text>')
        body.append(f'  <text x="{cx + 190}" y="{cy}" class="label" text-anchor="end">{size * 100 / grand:.1f}%</text>')
    return card(495, 205, 'Most Used Languages', '\n'.join(body))


def contributions_svg(user):
    calendar = user['contributionsCollection']['contributionCalendar']
    weeks = calendar['weeks']
    cell, gap, left, top = 11, 3, 40, 62
    width = left + len(weeks) * (cell + gap) + 20
    height = top + 7 * (cell + gap) + 40
    peak = max((day['contributionCount'] for week in weeks for day in week['contributionDays']), default=0) or 1

    def level(count):
        if count == 0:
            return 0
        return min(4, 1 + int(3 * count / peak))

    body = []
    last_month = None
    for w, week in enumerate(weeks):
        x = left + w * (cell + gap)
        for day in week['contributionDays']:
            date = dt.date.fromisoformat(day['date'])
            y = top + ((date.weekday() + 1) % 7) * (cell + gap)
            body.append(f'  <rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{HEAT[level(day["contributionCount"])]}">'
                        f'<title>{day["contributionCount"]} on {date:%d %b %Y}</title></rect>')
        first = dt.date.fromisoformat(week['contributionDays'][0]['date'])
        if first.month != last_month and first.day <= 7 and w < len(weeks) - 1:
            body.append(f'  <text x="{x}" y="{top - 8}" class="small">{first:%b}</text>')
            last_month = first.month
    for row, name in ((1, 'Mon'), (3, 'Wed'), (5, 'Fri')):
        body.append(f'  <text x="{left - 8}" y="{top + row * (cell + gap) + 9}" class="small" text-anchor="end">{name}</text>')
    legend_x = width - 20 - 5 * (cell + gap) - 70
    body.append(f'  <text x="{legend_x}" y="{height - 14}" class="small">Less</text>')
    for index, color in enumerate(HEAT):
        body.append(f'  <rect x="{legend_x + 30 + index * (cell + gap)}" y="{height - 24}" width="{cell}" height="{cell}" rx="2" fill="{color}"/>')
    body.append(f'  <text x="{legend_x + 34 + 5 * (cell + gap)}" y="{height - 14}" class="small">More</text>')
    body.append(f'  <text x="25" y="{height - 14}" class="small">{fmt(calendar["totalContributions"])} contributions in the last year</text>')
    return card(width, height, 'Contribution Calendar', '\n'.join(body))


def main():
    user = fetch()
    OUT.mkdir(exist_ok=True)
    (OUT / 'stats.svg').write_text(stats_svg(user), encoding='utf-8')
    (OUT / 'languages.svg').write_text(languages_svg(user), encoding='utf-8')
    (OUT / 'contributions.svg').write_text(contributions_svg(user), encoding='utf-8')
    print('Wrote', ', '.join(sorted(p.name for p in OUT.glob('*.svg'))))


if __name__ == '__main__':
    main()
