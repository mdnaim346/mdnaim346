"""Build the profile README artwork as SVG files from the GitHub GraphQL API.

Usage: GITHUB_TOKEN=... GH_USER=mdnaim346 python .github/scripts/generate_stats.py
Every picture is written twice, ``<name>-light.svg`` and ``<name>-dark.svg``, and the
README picks one with <picture>, so the cards match the reader's GitHub theme.
Only the Python standard library is used, so the workflow needs no install step.
"""
import base64
import datetime as dt
import json
import os
import urllib.request
from html import escape
from pathlib import Path

USER = os.environ.get('GH_USER', 'mdnaim346')
TOKEN = os.environ['GITHUB_TOKEN']
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'generated'

FONT = "-apple-system, 'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif"
THEMES = {
    'light': {'bg': '#ffffff', 'tint': '#e6f5f1', 'border': '#d1d9e0', 'title': '#0f766e', 'accent': '#0d9488',
              'text': '#1f2937', 'muted': '#59636e', 'warm': '#b45309', 'line': '#e5e9ed'},
    'dark': {'bg': '#0d1117', 'tint': '#0f2a2a', 'border': '#30363d', 'title': '#5eead4', 'accent': '#2dd4bf',
             'text': '#e6edf3', 'muted': '#9198a1', 'warm': '#fbbf24', 'line': '#21262d'},
}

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



def svg(width, height, label, style, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}">\n'
            f'<style>text {{ font-family: {FONT}; }}\n{style}</style>\n' + '\n'.join(body) + '\n</svg>\n')


def panel(t, width, height, fill=None):
    return (f'<rect x="0.5" y="0.5" rx="10" width="{width - 1}" height="{height - 1}" '
            f'fill="{fill or t["bg"]}" stroke="{t["border"]}"/>')


def txt(x, y, size, fill, value, weight=400, anchor='start'):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}">{escape(str(value))}</text>')


def fmt(number):
    return f'{number:,}'


FLOW = ['Demand', 'Batch plan', 'Semi-finished', 'Production', 'Packaging', 'Warehouse']


def hero_svg(t):
    """Name banner; the line below is the production flow of the ERP."""
    width, height, left, right, y, seconds = 846, 290, 80, 766, 216, 7
    step = (right - left) / (len(FLOW) - 1)
    avatar = base64.b64encode((ROOT / 'images' / 'avatar-hero.png').read_bytes()).decode()
    style = f"""
.pulse {{ animation: run {seconds}s linear infinite; }}
.halo {{ opacity: 0; transform-box: fill-box; transform-origin: center; animation: lit {seconds}s ease-out infinite; }}
@keyframes run {{ 0% {{ transform: translateX(0); opacity: 1; }} 88% {{ transform: translateX({right - left}px); opacity: 1; }}
  93%, 100% {{ transform: translateX({right - left}px); opacity: 0; }} }}
@keyframes lit {{ 0% {{ opacity: .55; transform: scale(.6); }} 16%, 100% {{ opacity: 0; transform: scale(1.5); }} }}
@media (prefers-reduced-motion: reduce) {{ .pulse, .halo {{ animation: none; }} }}
"""
    body = [f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t["tint"]}"/>'
            f'<stop offset="0.75" stop-color="{t["bg"]}"/></linearGradient></defs>',
            panel(t, width, height, 'url(#g)'),
            txt(40, 86, 50, t['text'], 'Naim Reza', 800),
            txt(40, 122, 21, t['title'], 'Odoo Developer and Python Backend Engineer', 600),
            txt(40, 151, 16, t['muted'], 'Building sales and manufacturing ERP at Betopia Group, Dhaka'),
            f'<image x="662" y="24" width="144" height="144" href="data:image/png;base64,{avatar}"/>',
            f'<line x1="{left}" y1="{y}" x2="{right}" y2="{y}" stroke="{t["accent"]}" stroke-opacity="0.45" stroke-width="2"/>']
    for index, name in enumerate(FLOW):
        x = left + index * step
        delay = index * seconds * 0.88 / (len(FLOW) - 1)
        body.append(f'<circle class="halo" style="animation-delay:{delay:.2f}s" cx="{x:.1f}" cy="{y}" r="18" fill="{t["accent"]}"/>')
        body.append(f'<circle cx="{x:.1f}" cy="{y}" r="8" fill="{t["bg"]}" stroke="{t["accent"]}" stroke-width="3"/>')
        body.append(txt(x, y + 36, 15, t['text'], name, 600, 'middle'))
    body.append(f'<circle class="pulse" cx="{left}" cy="{y}" r="5" fill="{t["warm"]}"/>')
    return svg(width, height, 'Naim Reza, Odoo Developer and Python Backend Engineer', style, body)


def fact_svg(t, value, label):
    return svg(160, 80, f'{value} {label}', '', [
        panel(t, 160, 80), txt(80, 39, 25, t['title'], value, 800, 'middle'),
        txt(80, 62, 13.5, t['muted'], label, 400, 'middle')])


def calendar_days(user):
    weeks = user['contributionsCollection']['contributionCalendar']['weeks']
    return [(dt.date.fromisoformat(day['date']), day['contributionCount'])
            for week in weeks for day in week['contributionDays']]


def fetch_all_days():
    """Every day since the account was created; the API returns at most one year per query."""
    def query(text):
        request = urllib.request.Request(
            'https://api.github.com/graphql',
            data=json.dumps({'query': text, 'variables': {'login': USER}}).encode(),
            headers={'Authorization': f'bearer {TOKEN}', 'Content-Type': 'application/json'},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.load(response)
        if payload.get('errors'):
            raise SystemExit(f"GitHub API error: {payload['errors']}")
        return payload['data']['user']

    years = query('query($login: String!) { user(login: $login) { contributionsCollection { contributionYears } } }')
    fields = ' '.join(
        f'y{year}: contributionsCollection(from: "{year}-01-01T00:00:00Z", to: "{year}-12-31T23:59:59Z") '
        '{ contributionCalendar { weeks { contributionDays { date contributionCount } } } }'
        for year in years['contributionsCollection']['contributionYears'])
    data = query(f'query($login: String!) {{ user(login: $login) {{ {fields} }} }}')
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=6))).date()  # Dhaka
    days = {dt.date.fromisoformat(day['date']): day['contributionCount']
            for year in data.values() for week in year['contributionCalendar']['weeks']
            for day in week['contributionDays']}
    return sorted((date, count) for date, count in days.items() if date <= today)


def streaks(days):
    """Return (current, longest), each as (length, first day, last day)."""
    longest = current = (0, None, None)
    for index, (date, count) in enumerate(days):
        if count:
            current = (current[0] + 1, current[1] or date, date)
            longest = max(longest, current, key=lambda item: item[0])
        elif index < len(days) - 1:  # today may still get a contribution
            current = (0, None, None)
    return current, longest


def streak_svg(days, t):
    width, height = 640, 206
    current, longest = streaks(days)
    first = next(date for date, count in days if count)

    def span(streak):
        if not streak[0]:
            return 'Contribute today to start'
        if streak[1] == streak[2]:
            return f'{streak[1].day} {streak[1]:%b}'
        return f'{streak[1].day} {streak[1]:%b} to {streak[2].day} {streak[2]:%b}'

    style = """
.flame { transform-box: fill-box; transform-origin: 50% 100%; animation: flick 1.8s ease-in-out infinite; }
@keyframes flick { 50% { transform: scale(1.08, .94); } }
@media (prefers-reduced-motion: reduce) { .flame { animation: none; } }
"""
    body = [panel(t, width, height)]
    for x in (213, 427):
        body.append(f'<line x1="{x}" x2="{x}" y1="32" y2="{height - 32}" stroke="{t["line"]}"/>')
    sides = ((107, fmt(sum(count for _date, count in days)), 'Total contributions', f'Since {first.day} {first:%b %Y}'),
             (533, longest[0], 'Longest streak', span(longest)))
    for x, value, label, note in sides:
        body.append(txt(x, 92, 34, t['text'], value, 800, 'middle'))
        body.append(txt(x, 124, 16, t['text'], label, 600, 'middle'))
        body.append(txt(x, 150, 13.5, t['muted'], note, 400, 'middle'))
    body.append(f'<circle cx="320" cy="80" r="43" fill="none" stroke="{t["accent"]}" stroke-width="5"/>')
    body.append(f'<circle cx="320" cy="37" r="17" fill="{t["bg"]}"/>')
    body.append(f'<path class="flame" fill="{t["warm"]}" d="M320 20c1 6 10 10 10 19a10 10 0 0 1-20 0c0-4 2-7 4-9 0 3 1 5 3 5 3-4 1-9 3-15z"/>')
    body.append(txt(320, 92, 34, t['text'], current[0], 800, 'middle'))
    body.append(txt(320, 152, 16, t['title'], 'Current streak', 700, 'middle'))
    body.append(txt(320, 176, 13.5, t['muted'], span(current), 400, 'middle'))
    return svg(width, height, f'Current streak {current[0]} days, longest streak {longest[0]} days', style, body)


def stats_svg(user, t):
    days = calendar_days(user)
    total = sum(count for _date, count in days)
    active = sum(1 for _date, count in days if count)
    best_date, best = max(days, key=lambda item: item[1])
    rows = [
        ('Contributions', fmt(total)),
        ('Active days', fmt(active)),
        ('Average per active day', f'{total / max(1, active):.1f}'),
        ('Busiest day', f'{best} on {best_date.day} {best_date:%b}'),
        ('Public repositories', fmt(user['repositories']['totalCount'])),
    ]
    body = [panel(t, 412, 212), txt(22, 36, 17, t['title'], 'The last 12 months', 700)]
    for index, (label, value) in enumerate(rows):
        y = 70 + index * 29
        if index:
            body.append(f'<line x1="22" x2="390" y1="{y - 20}" y2="{y - 20}" stroke="{t["line"]}"/>')
        body.append(txt(22, y, 14.5, t['muted'], label))
        body.append(txt(390, y, 14.5, t['text'], value, 700, 'end'))
    return svg(412, 212, 'GitHub activity in the last 12 months', '', body)


def languages_svg(user, t):
    totals, colors = {}, {}
    for repo in user['repositories']['nodes']:
        for edge in repo['languages']['edges']:
            name = edge['node']['name']
            totals[name] = totals.get(name, 0) + edge['size']
            colors[name] = edge['node']['color'] or t['muted']
    grand = sum(totals.values()) or 1
    top = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:6]
    body = [panel(t, 412, 212), txt(22, 36, 17, t['title'], 'Languages in public repositories', 700),
            '<defs><clipPath id="bar"><rect x="22" y="56" width="368" height="12" rx="6"/></clipPath></defs>',
            f'<g clip-path="url(#bar)"><rect x="22" y="56" width="368" height="12" fill="{t["line"]}"/>']
    x = 22.0
    for name, size in top:
        width = 368 * size / grand
        body.append(f'<rect x="{x:.2f}" y="56" width="{width:.2f}" height="12" fill="{colors[name]}"/>')
        x += width
    body.append('</g>')
    for index, (name, size) in enumerate(top):
        cx, cy = 28 + (index % 2) * 194, 104 + (index // 2) * 36
        body.append(f'<circle cx="{cx}" cy="{cy - 5}" r="5.5" fill="{colors[name]}"/>')
        body.append(txt(cx + 14, cy, 14.5, t['text'], name, 600))
        body.append(txt(cx + 168, cy, 14.5, t['muted'], f'{size * 100 / grand:.1f}%', 400, 'end'))
    return svg(412, 212, 'Languages in public repositories', '', body)


def activity_svg(user, t, days=31):
    """Line graph of daily contributions for the last ``days`` days."""
    points = calendar_days(user)
    if not points[-1][1]:
        points.pop()  # today has no contributions yet
    points = points[-days:]
    width, height, left, right, top, bottom = 846, 290, 50, 40, 66, 44
    plot_w, plot_h = width - left - right, height - top - bottom
    peak = max(count for _date, count in points)
    step = max(1, -(-peak // 4))
    base = top + plot_h

    def px(index):
        return left + plot_w * index / (len(points) - 1)

    def py(count):
        return base - plot_h * count / (step * 4)

    total = sum(count for _date, count in points)
    body = [f'<defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{t["accent"]}" stop-opacity="0.32"/>'
            f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></linearGradient></defs>',
            panel(t, width, height), txt(22, 36, 17, t['title'], 'Daily contributions', 700),
            txt(width - 22, 36, 14, t['muted'], f'{fmt(total)} in the last {days} days', 400, 'end')]
    for tick in range(5):
        y = py(step * tick)
        body.append(f'<line x1="{left}" x2="{width - right}" y1="{y:.1f}" y2="{y:.1f}" stroke="{t["line"]}"/>')
        body.append(txt(left - 10, y + 4, 12, t['muted'], step * tick, 400, 'end'))
    for index in range(0, len(points), 5):
        date = points[index][0]
        body.append(txt(px(index), base + 24, 12, t['muted'], f'{date.day} {date:%b}', 400, 'middle'))
    line = ' '.join(f'{px(i):.1f},{py(count):.1f}' for i, (_date, count) in enumerate(points))
    body.append(f'<polygon points="{left},{base} {line} {width - right},{base}" fill="url(#area)"/>')
    body.append(f'<polyline points="{line}" fill="none" stroke="{t["accent"]}" stroke-width="2.5" stroke-linejoin="round"/>')
    for index, (_date, count) in enumerate(points):
        body.append(f'<circle cx="{px(index):.1f}" cy="{py(count):.1f}" r="3.5" fill="{t["bg"]}" stroke="{t["accent"]}" stroke-width="2"/>')
    if peak:
        top_index = max(range(len(points)), key=lambda i: points[i][1])
        body.append(f'<circle cx="{px(top_index):.1f}" cy="{py(peak):.1f}" r="5" fill="{t["warm"]}"/>')
        body.append(txt(px(top_index), py(peak) - 10, 13, t['warm'], peak, 700, 'middle'))
    return svg(width, height, f'Daily contributions for the last {days} days', '', body)


# Featured projects. ``repo`` None means private client work.
PROJECTS = [
    {'slug': 'akboria-erp', 'title': 'Akboria ERP', 'repo': None, 'language': ('Python', '#3572A5'),
     'icon': 'M3 21V10l6 4v-4l6 4V4h5v17z M8 18h2 M14 18h2',
     'desc': 'Food manufacturing from demand to warehouse, with lot tracing, quality control and sales APIs.',
     'tech': 'Odoo 19, OWL JS, PostgreSQL'},
    {'slug': 'school-management', 'title': 'School Management', 'repo': 'SchoolManagement--ODOO-',
     'icon': 'M2 9l10-5 10 5-10 5z M6 11.5V17c3 2.5 9 2.5 12 0v-5.5 M22 9v6',
     'desc': 'Attendance, exams with GPA, report cards, promotion, SMS and a parent portal. 41 tests.',
     'tech': 'Odoo 19, OWL JS, QWeb'},
    {'slug': 'smart-manufacturing-control', 'title': 'Smart Manufacturing Control', 'repo': None,
     'language': ('Dart', '#00B4AB'),
     'icon': 'M7 2h10a1 1 0 0 1 1 1v18a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1z M9 12l2 2 4-4 M11 19h2',
     'desc': 'Factory floor app on Odoo 19: batch plans, work orders, stock by lot and requisitions.',
     'tech': 'Flutter, Riverpod, Odoo 19'},
    {'slug': 'online-training-academy', 'title': 'Online Training Academy', 'repo': 'Online-Training-Academy',
     'icon': 'M3 4h18v12H3z M10 7.5v5l4.5-2.5z M8 20h8 M12 16v4',
     'desc': 'Courses, enrollment, attendance, Stripe payments, certificates and a student portal.',
     'tech': 'Odoo 17, OWL JS, Stripe'},
    {'slug': 'copilot-agent', 'title': 'AI Copilot Agent', 'repo': 'Copilot-Agents',
     'icon': 'M5 8h14v11H5z M12 8V4 M9 13v1.5 M15 13v1.5 M2 12v3 M22 12v3',
     'desc': 'Assistant inside Odoo: a FastAPI service detects intent and Odoo answers from live data.',
     'tech': 'Python, FastAPI, Odoo'},
    {'slug': 'smart-inventory', 'title': 'Smart Inventory', 'repo': 'Smart-Inventory-System',
     'icon': 'M12 2l9 5v10l-9 5-9-5V7z M3 7l9 5 9-5 M12 12v10',
     'desc': 'Spots low stock early, creates restock purchase orders and shows demand risk.',
     'tech': 'Odoo 17, OWL JS, Purchase'},
    {'slug': 'mini-messenger', 'title': 'Real-time Mini Messenger', 'repo': 'Mini-Messenger-App',
     'icon': 'M3 4h18v13H10l-5 4v-4H3z M8 10.5h.01 M12 10.5h.01 M16 10.5h.01',
     'desc': 'Chat inside Odoo: one-to-one and group messages, delivered instantly through the bus.',
     'tech': 'Odoo 17, OWL JS, Bus'},
    {'slug': 'enterprise-security-auth', 'title': 'Enterprise Security Auth', 'repo': 'Enterprise-Security-Authentication',
     'icon': 'M12 2l8 3v6c0 5-3.5 9-8 11-4.5-2-8-6-8-11V5z M9 12l2 2 4-4',
     'desc': 'One-time password login, failed login and session tracking, and an audit log.',
     'tech': 'Odoo 17, QWeb, SCSS'},
]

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


def project_svg(project, repo, t):
    width, height = 412, 158
    language = project.get('language', ('Python', '#3572A5'))
    if repo and repo.get('primaryLanguage'):
        language = (repo['primaryLanguage']['name'], repo['primaryLanguage']['color'] or t['muted'])
    body = [panel(t, width, height),
            f'<rect x="20" y="20" width="40" height="40" rx="9" fill="{t["tint"]}"/>',
            f'<path transform="translate(28 28)" d="{project["icon"]}" fill="none" stroke="{t["accent"]}" '
            'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>',
            txt(74, 37, 17, t['text'], project['title'], 700),
            txt(74, 57, 13, t['muted'], project['tech'])]
    for index, line in enumerate(wrap(project['desc'], 54)):
        body.append(txt(20, 87 + index * 20, 14, t['text'], line))
    y = height - 17
    body.append(f'<circle cx="26" cy="{y - 4.5}" r="5.5" fill="{language[1]}"/>')
    body.append(txt(38, y, 13, t['muted'], language[0]))
    if project['repo'] is None:
        body.append(f'<path transform="translate(112 {y - 12}) scale(0.85)" fill="{t["muted"]}" d="{ICON_LOCK}"/>')
        body.append(txt(131, y, 13, t['muted'], 'Private client work'))
    else:
        x = width - 20
        for icon, count in ((ICON_FORK, repo and repo['forkCount']), (ICON_STAR, repo and repo['stargazerCount'])):
            if count:
                body.append(txt(x, y, 13, t['muted'], count, 400, 'end'))
                x -= 8 * len(str(count)) + 18
                body.append(f'<path transform="translate({x} {y - 12}) scale(0.85)" fill="{t["muted"]}" d="{icon}"/>')
                x -= 14
    return svg(width, height, f"{project['title']}: {project['desc']}", '', body)


def main():
    user = fetch()
    all_days = fetch_all_days()
    repos = fetch_repos([project['repo'] for project in PROJECTS])
    (OUT / 'projects').mkdir(parents=True, exist_ok=True)
    for theme, t in THEMES.items():
        pictures = {
            'hero': hero_svg(t),
            'fact-problems': fact_svg(t, '900+', 'problems solved'),
            'fact-champion': fact_svg(t, '2×', 'contest champion'),
            'fact-odoo': fact_svg(t, '16, 17, 19', 'Odoo versions'),
            'fact-degree': fact_svg(t, 'B.Sc.', 'Computer Science'),
            'streak': streak_svg(all_days, t),
            'stats': stats_svg(user, t),
            'languages': languages_svg(user, t),
            'activity': activity_svg(user, t),
        }
        for project in PROJECTS:
            pictures[f"projects/{project['slug']}"] = project_svg(project, repos.get(project['repo']), t)
        for name, content in pictures.items():
            (OUT / f'{name}-{theme}.svg').write_text(content, encoding='utf-8')
    print('Wrote', len(list(OUT.rglob('*.svg'))), 'files')


if __name__ == '__main__':
    main()
