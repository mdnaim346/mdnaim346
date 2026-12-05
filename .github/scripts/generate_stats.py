"""Build the profile stat cards as SVG files from the GitHub GraphQL API.

Usage: GITHUB_TOKEN=... GH_USER=mdnaim346 python .github/scripts/generate_stats.py
Writes generated/stats.svg, generated/languages.svg, generated/contributions.svg,
generated/activity.svg (31 day line graph)
and one pinned-repo style card per featured project in generated/projects/.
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


# Featured projects shown as pinned-repo cards. ``repo`` None means private client work.
PROJECTS = [
    {'slug': 'akboria-erp', 'title': 'Akboria ERP', 'repo': None, 'badge': 'Current',
     'language': ('Python', '#3572A5'),
     'desc': 'Production Odoo 19 ERP for a food manufacturing group: '
             'multi-step production, lot tracing, QC and sales APIs.',
     'tech': 'Odoo 19 · OWL JS · PostgreSQL · REST API'},
    {'slug': 'school-management', 'title': 'School Management', 'repo': 'SchoolManagement--ODOO-', 'badge': 'New',
     'desc': 'School ERP on Odoo 19: attendance, exams with GPA, report '
             'cards, promotion, SMS and a parent portal.',
     'tech': 'Odoo 19 · OWL JS · QWeb · 41 tests'},
    {'slug': 'smart-manufacturing-control', 'title': 'Smart Manufacturing Control', 'repo': None, 'badge': 'Current',
     'language': ('Dart', '#00B4AB'),
     'desc': 'Flutter app for the factory floor on Odoo 19: batch plans, '
             'work orders, stock by lot and requisitions.',
     'tech': 'Flutter · Riverpod · Odoo 19'},
    {'slug': 'online-training-academy', 'title': 'Online Training Academy', 'repo': 'Online-Training-Academy',
     'desc': 'Training platform: courses, enrollment, attendance, Stripe payments, '
             'certificates and a student portal.',
     'tech': 'Odoo 17 · OWL JS · QWeb · Stripe'},
    {'slug': 'copilot-agent', 'title': 'AI Copilot Agent', 'repo': 'Copilot-Agents',
     'desc': 'Business assistant inside Odoo: a FastAPI service detects intent and Odoo '
             'answers from live ERP data.',
     'tech': 'Python · FastAPI · Odoo'},
    {'slug': 'smart-inventory', 'title': 'AI-Powered Smart Inventory', 'repo': 'Smart-Inventory-System',
     'desc': 'Spots low stock early, creates restock purchase orders on '
             'its own and shows demand risk on a dashboard.',
     'tech': 'Odoo 17 · OWL JS · Purchase'},
    {'slug': 'mini-messenger', 'title': 'Real-time Mini Messenger', 'repo': 'Mini-Messenger-App',
     'desc': 'WhatsApp-style chat inside Odoo: one-to-one and group '
             'chats, delivered instantly through the bus.',
     'tech': 'Odoo 17 · OWL JS · Bus'},
    {'slug': 'enterprise-security-auth', 'title': 'Enterprise Security Auth', 'repo': 'Enterprise-Security-Authentication',
     'desc': 'OTP login, failed login and session tracking, an audit log and a security '
             'test console for administrators.',
     'tech': 'Odoo 17 · QWeb · SCSS'},
]

ICON_REPO = ('M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5'
             'h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1'
             'v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1'
             '-.4.2l-1.45-1.087a.25.25 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z')
ICON_LOCK = ('M4 4a4 4 0 0 1 8 0v2h.25c.966 0 1.75.784 1.75 1.75v5.5A1.75 1.75 0 0 1 12.25 15h-8.5A1.75 1.75 0 0 1 '
             '2 13.25v-5.5C2 6.784 2.784 6 3.75 6H4Zm8.25 3.5h-8.5a.25.25 0 0 0-.25.25v5.5c0 .138.112.25.25.25h8.5a.25'
             '.25 0 0 0 .25-.25v-5.5a.25.25 0 0 0-.25-.25ZM10.5 6V4a2.5 2.5 0 1 0-5 0v2Z')
ICON_STAR = ('M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751'
             '.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 '
             '.416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z')
ICON_FORK = ('M5 5.372v.878c0 .414.336.75.75.75h4.5a.75.75 0 0 0 .75-.75v-.878a2.25 2.25 0 1 1 1.5 0v.878a2.25 2.25 '
             '0 0 1-2.25 2.25h-1.5v2.128a2.251 2.251 0 1 1-1.5 0V8.5h-1.5A2.25 2.25 0 0 1 3.5 6.25v-.878a2.25 2.25 0 1 '
             '1 1.5 0ZM5 3.25a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Zm6.75.75a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5Zm-3 '
             '8.75a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Z')
BADGE_COLORS = {'Current': ('#0f766e', '#ccfbf1'), 'New': ('#7c3aed', '#ede9fe')}


def fetch_repos(names):
    names = [name for name in names if name]
    if not names:
        return {}
    fields = ' '.join(
        f'r{i}: repository(owner: $login, name: "{name}") '
        '{ name stargazerCount forkCount primaryLanguage { name color } }'
        for i, name in enumerate(names)
    )
    request = urllib.request.Request(
        'https://api.github.com/graphql',
        data=json.dumps({'query': f'query($login: String!) {{ {fields} }}', 'variables': {'login': USER}}).encode(),
        headers={'Authorization': f'bearer {TOKEN}', 'Content-Type': 'application/json'},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    return {repo['name']: repo for repo in (payload.get('data') or {}).values() if repo}


def wrap(text, limit):
    lines, line = [], ''
    for word in text.split():
        if line and len(line) + 1 + len(word) > limit:
            lines.append(line)
            line = word
        else:
            line = f'{line} {word}'.strip()
    return lines + ([line] if line else [])


def project_svg(project, repo):
    width, height = 400, 150
    private = project['repo'] is None
    if repo and repo.get('primaryLanguage'):
        language = (repo['primaryLanguage']['name'], repo['primaryLanguage']['color'] or MUTED)
    else:
        language = project.get('language', ('Python', '#3572A5'))
    lines = wrap(project['desc'], 58)[:2]
    if len(wrap(project['desc'], 58)) > 2:
        lines[-1] = lines[-1].rstrip('.,') + '…'
    parts = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(project['title'])}">
  <style>
    .t {{ font: 600 16px {FONT}; fill: {TITLE}; }}
    .d {{ font: 400 13px {FONT}; fill: {TEXT}; }}
    .m {{ font: 400 12px {FONT}; fill: {MUTED}; }}
    .b {{ font: 700 10.5px {FONT}; }}
  </style>
  <rect x="0.5" y="0.5" rx="8" width="{width - 1}" height="{height - 1}" fill="{BG}" stroke="{BORDER}"/>
  <path transform="translate(20 20)" fill="{MUTED}" d="{ICON_LOCK if private else ICON_REPO}"/>
  <text x="44" y="33" class="t">{escape(project['title'])}</text>"""]
    badge = project.get('badge')
    if badge:
        bg, fg = BADGE_COLORS.get(badge, (BORDER, TEXT))
        bw = 12 + 6.6 * len(badge)
        parts.append(f'  <rect x="{width - 20 - bw:.1f}" y="18" width="{bw:.1f}" height="20" rx="10" fill="{bg}"/>'
                     f'<text x="{width - 20 - bw / 2:.1f}" y="32" class="b" fill="{fg}" text-anchor="middle">{badge}</text>')
    for index, line in enumerate(lines):
        parts.append(f'  <text x="20" y="{62 + index * 19}" class="d">{escape(line)}</text>')
    parts.append(f'  <text x="20" y="{62 + len(lines) * 19 + 4}" class="m">{escape(project["tech"])}</text>')
    y = height - 18
    parts.append(f'  <circle cx="26" cy="{y - 4}" r="6" fill="{language[1]}"/>'
                 f'<text x="38" y="{y}" class="m">{escape(language[0])}</text>')
    x = 38 + 7.2 * len(language[0]) + 22
    if private:
        parts.append(f'  <path transform="translate({x:.0f} {y - 12}) scale(0.8)" fill="{MUTED}" d="{ICON_LOCK}"/>'
                     f'<text x="{x + 18:.0f}" y="{y}" class="m">Private client work</text>')
    else:
        stars = repo['stargazerCount'] if repo else 0
        forks = repo['forkCount'] if repo else 0
        parts.append(f'  <path transform="translate({x:.0f} {y - 12}) scale(0.8)" fill="{MUTED}" d="{ICON_STAR}"/>'
                     f'<text x="{x + 18:.0f}" y="{y}" class="m">{stars}</text>')
        x += 18 + 8 * len(str(stars)) + 18
        parts.append(f'  <path transform="translate({x:.0f} {y - 12}) scale(0.8)" fill="{MUTED}" d="{ICON_FORK}"/>'
                     f'<text x="{x + 18:.0f}" y="{y}" class="m">{forks}</text>')
    parts.append('</svg>\n')
    return '\n'.join(parts)


def activity_svg(user, days=31):
    """Line graph of daily contributions for the last ``days`` days."""
    all_days = [d for week in user['contributionsCollection']['contributionCalendar']['weeks']
                for d in week['contributionDays']]
    points = [(dt.date.fromisoformat(d['date']), d['contributionCount']) for d in all_days][-days:]
    width, height = 1000, 340
    left, right, top, bottom = 60, 30, 60, 60
    plot_w, plot_h = width - left - right, height - top - bottom
    peak = max((count for _date, count in points), default=0)
    step = max(1, -(-peak // 4))
    y_max = step * 4 or 4

    def px(index):
        return left + plot_w * index / max(1, len(points) - 1)

    def py(count):
        return top + plot_h - plot_h * count / y_max

    body = [f'  <defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{TITLE}" stop-opacity="0.35"/>'
            f'<stop offset="1" stop-color="{TITLE}" stop-opacity="0"/></linearGradient></defs>']
    for tick in range(5):
        value = step * tick
        y = py(value)
        body.append(f'  <line x1="{left}" y1="{y:.1f}" x2="{width - right}" y2="{y:.1f}" stroke="{BORDER}" stroke-dasharray="4 4"/>')
        body.append(f'  <text x="{left - 12}" y="{y + 4:.1f}" class="small" text-anchor="end">{value}</text>')
    for index, (date, _count) in enumerate(points):
        x = px(index)
        if index % 2 == 0 or index == len(points) - 1:
            body.append(f'  <line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + plot_h}" stroke="{BORDER}" stroke-opacity="0.45"/>')
            body.append(f'  <text x="{x:.1f}" y="{top + plot_h + 20}" class="small" text-anchor="middle">{date.day}</text>')
    body.append(f'  <line x1="{left}" y1="{top + plot_h}" x2="{width - right}" y2="{top + plot_h}" stroke="{MUTED}" stroke-opacity="0.6"/>')
    line = ' '.join(f'{px(i):.1f},{py(c):.1f}' for i, (_d, c) in enumerate(points))
    area = f'{px(0):.1f},{top + plot_h} {line} {px(len(points) - 1):.1f},{top + plot_h}'
    body.append(f'  <polygon points="{area}" fill="url(#area)"/>')
    body.append(f'  <polyline points="{line}" fill="none" stroke="{TITLE}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>')
    for index, (date, count) in enumerate(points):
        body.append(f'  <circle cx="{px(index):.1f}" cy="{py(count):.1f}" r="4.5" fill="{BG}" stroke="{TITLE}" stroke-width="2.5">'
                    f'<title>{count} on {date:%d %b %Y}</title></circle>')
    first, last = points[0][0], points[-1][0]
    total = sum(count for _date, count in points)
    body.append(f'  <text x="{width - right}" y="35" class="small" text-anchor="end">{first:%d %b} – {last:%d %b %Y} · {fmt(total)} contributions</text>')
    body.append(f'  <text x="{left + plot_w / 2:.0f}" y="{height - 14}" class="small" text-anchor="middle">Days</text>')
    body.append(f'  <text x="18" y="{top + plot_h / 2:.0f}" class="small" text-anchor="middle" '
                f'transform="rotate(-90 18 {top + plot_h / 2:.0f})">Contributions</text>')
    return card(width, height, f"{user['name'] or USER}'s Contribution Graph", '\n'.join(body))


def main():
    user = fetch()
    OUT.mkdir(exist_ok=True)
    (OUT / 'stats.svg').write_text(stats_svg(user), encoding='utf-8')
    (OUT / 'languages.svg').write_text(languages_svg(user), encoding='utf-8')
    (OUT / 'contributions.svg').write_text(contributions_svg(user), encoding='utf-8')
    (OUT / 'activity.svg').write_text(activity_svg(user), encoding='utf-8')
    repos = fetch_repos([project['repo'] for project in PROJECTS])
    (OUT / 'projects').mkdir(exist_ok=True)
    for project in PROJECTS:
        svg = project_svg(project, repos.get(project['repo']))
        (OUT / 'projects' / f"{project['slug']}.svg").write_text(svg, encoding='utf-8')
    print('Wrote', ', '.join(sorted(p.name for p in OUT.rglob('*.svg'))))


if __name__ == '__main__':
    main()
