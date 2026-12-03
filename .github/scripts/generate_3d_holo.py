import json
import math
import os
import urllib.request
from datetime import datetime, timedelta, timezone

TOKEN = os.environ.get("GITHUB_TOKEN", "")
USERNAME = os.environ.get("USERNAME", "6910210718")
OUT_DIR = os.environ.get("OUT_DIR", "assets")

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: STARGAZERS, direction: DESC}) {
      totalCount
      nodes {
        stargazerCount
        primaryLanguage { name color }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
  }
}
"""

def fetch_github_data():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "SCI-PSU-3D-Holo-Engine"
        },
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))["data"]["user"]

def compute_streaks(days):
    if not days:
        return 0, 0
    longest = 0
    curr = 0
    for d in days:
        if d["contributionCount"] > 0:
            curr += 1
            longest = max(longest, curr)
        else:
            curr = 0
    active = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx]["contributionCount"] == 0:
        idx -= 1
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        active += 1
        idx -= 1
    return active, longest

def build_3d_terrain_svg(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    total_contribs = cal["totalContributions"]
    all_days = [d for w in weeks for d in w["contributionDays"]]
    max_day = max([d["contributionCount"] for d in all_days] + [1])
    active_streak, longest_streak = compute_streaks(all_days)

    tile_w = 9.6
    tile_h = 4.9
    origin_x = 382.0
    origin_y = 122.0
    max_h = 68.0

    prisms = []
    beacons = []

    for w_idx, week in enumerate(weeks):
        for d_idx, day in enumerate(week["contributionDays"]):
            cnt = day["contributionCount"]
            x = origin_x + (w_idx - d_idx) * tile_w
            y = origin_y + (w_idx + d_idx) * tile_h

            if cnt == 0:
                h = 2.5
                c_top, c_left, c_right = "#111C30", "#0B1322", "#080E1A"
            else:
                ratio = math.sqrt(cnt / max_day)
                h = 7.0 + ratio * max_h
                if ratio >= 0.72:
                    c_top, c_left, c_right = "#FACC15", "#CA8A04", "#854D0E"
                elif ratio >= 0.38:
                    c_top, c_left, c_right = "#38BDF8", "#0284C7", "#0369A1"
                else:
                    c_top, c_left, c_right = "#0EA5E9", "#003C71", "#00264D"

            wave_delay = round((w_idx * 0.045 + d_idx * 0.035), 2)
            pulse_dy = -round(min(7.5, 2.0 + (cnt / max_day) * 5.5), 1)

            top_pts = f"{x:.1f},{y-h-tile_h:.1f} {x+tile_w:.1f},{y-h:.1f} {x:.1f},{y-h+tile_h:.1f} {x-tile_w:.1f},{y-h:.1f}"
            left_pts = f"{x-tile_w:.1f},{y-h:.1f} {x:.1f},{y-h+tile_h:.1f} {x:.1f},{y+tile_h:.1f} {x-tile_w:.1f},{y:.1f}"
            right_pts = f"{x:.1f},{y-h+tile_h:.1f} {x+tile_w:.1f},{y-h:.1f} {x+tile_w:.1f},{y:.1f} {x:.1f},{y+tile_h:.1f}"

            anim = ""
            if cnt > 0:
                anim = (
                    f'<animateTransform attributeName="transform" type="translate" '
                    f'values="0,18; 0,{pulse_dy}; 0,0" dur="3.4s" begin="{wave_delay}s" '
                    f'calcMode="spline" keyTimes="0;0.45;1" keySplines="0.16 1 0.3 1; 0.4 0 0.2 1" repeatCount="indefinite"/>'
                )

            prisms.append(
                f'<g>{anim}'
                f'<polygon points="{left_pts}" fill="{c_left}" stroke="#060B14" stroke-width="0.35"/>'
                f'<polygon points="{right_pts}" fill="{c_right}" stroke="#060B14" stroke-width="0.35"/>'
                f'<polygon points="{top_pts}" fill="{c_top}" stroke="#060B14" stroke-width="0.35"/>'
                f'</g>'
            )

            if cnt >= max(2, int(max_day * 0.65)):
                beacons.append(
                    f'<g>'
                    f'<line x1="{x:.1f}" y1="{y-h:.1f}" x2="{x:.1f}" y2="{y-h-28:.1f}" stroke="#FACC15" stroke-width="1.2" stroke-opacity="0.8">'
                    f'<animate attributeName="opacity" values="0.2;1;0.2" dur="2.2s" begin="{wave_delay}s" repeatCount="indefinite"/></line>'
                    f'<circle cx="{x:.1f}" cy="{y-h-6:.1f}" r="2.4" fill="#FACC15">'
                    f'<animateTransform attributeName="transform" type="translate" values="0,0; 0,-26" dur="2.2s" begin="{wave_delay}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="opacity" values="1;0" dur="2.2s" begin="{wave_delay}s" repeatCount="indefinite"/></circle>'
                    f'</g>'
                )

    now_th = (datetime.now(timezone.utc) + timedelta(hours=7)).strftime("%Y-%m-%d %H:%M ICT")

    return f"""<svg width="100%" viewBox="0 0 1200 445" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="holoBg" x1="0" y1="0" x2="1200" y2="445" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#04070F"/>
      <stop offset="50%" stop-color="#091528"/>
      <stop offset="100%" stop-color="#04070F"/>
    </linearGradient>
    <linearGradient id="holoBorder" x1="0" y1="0" x2="1200" y2="445" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#003C71"/>
      <stop offset="50%" stop-color="#38BDF8" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="#FACC15"/>
    </linearGradient>
    <linearGradient id="sweepBeam" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0"/>
      <stop offset="50%" stop-color="#38BDF8" stop-opacity="0.4"/>
      <stop offset="100%" stop-color="#FACC15" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="holoClip"><rect x="2" y="2" width="1196" height="441" rx="16"/></clipPath>
  </defs>

  <g clip-path="url(#holoClip)">
    <rect width="1200" height="445" fill="url(#holoBg)"/>
    <text x="32" y="38" fill="#FACC15" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="13" font-weight="700" letter-spacing="1.5">3D ISOMETRIC CONTRIBUTION HOLOGRAM</text>
    <text x="32" y="58" fill="#94A3B8" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11.5">KINETIC TERRAIN EXTRUSION • SYNCED: {now_th}</text>

    <g transform="translate(745, 22)">
      <rect width="135" height="42" rx="8" fill="#003C71" fill-opacity="0.45" stroke="#38BDF8" stroke-opacity="0.45"/>
      <text x="14" y="18" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="10">TOTAL 365D</text>
      <text x="14" y="34" fill="#38BDF8" font-family="ui-monospace, monospace" font-size="15" font-weight="700">{total_contribs}</text>

      <rect x="145" width="135" height="42" rx="8" fill="#003C71" fill-opacity="0.45" stroke="#FACC15" stroke-opacity="0.45"/>
      <text x="159" y="18" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="10">PEAK DAY</text>
      <text x="159" y="34" fill="#FACC15" font-family="ui-monospace, monospace" font-size="15" font-weight="700">{max_day} commits</text>

      <rect x="290" width="135" height="42" rx="8" fill="#003C71" fill-opacity="0.45" stroke="#10B981" stroke-opacity="0.45"/>
      <text x="304" y="18" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="10">BEST STREAK</text>
      <text x="304" y="34" fill="#10B981" font-family="ui-monospace, monospace" font-size="15" font-weight="700">{longest_streak} days</text>
    </g>

    <g>{''.join(prisms)}</g>
    <g>{''.join(beacons)}</g>

    <polygon points="315,120 382,86 450,120 382,154" fill="url(#sweepBeam)">
      <animateTransform attributeName="transform" type="translate" values="0,0; 498,254; 0,0" dur="7.5s" calcMode="spline" keyTimes="0;0.5;1" keySplines="0.45 0 0.55 1; 0.45 0 0.55 1" repeatCount="indefinite"/>
    </polygon>

    <g transform="translate(32, 412)">
      <rect width="12" height="12" rx="2" fill="#003C71"/><text x="18" y="10" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="11">LOW</text>
      <rect x="65" width="12" height="12" rx="2" fill="#38BDF8"/><text x="83" y="10" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="11">HIGH</text>
      <rect x="135" width="12" height="12" rx="2" fill="#FACC15"/><text x="153" y="10" fill="#FACC15" font-family="ui-monospace, monospace" font-size="11" font-weight="700">PEAK SPIRE + BEACON</text>
    </g>
    <text x="1168" y="422" text-anchor="end" fill="#64748B" font-family="ui-monospace, monospace" font-size="11">ACTIVE STREAK: {active_streak} DAYS</text>
  </g>
  <rect x="2" y="2" width="1196" height="441" rx="16" stroke="url(#holoBorder)" stroke-width="1.3"/>
</svg>
"""

def build_3d_telemetry_svg(user):
    cc = user["contributionsCollection"]
    repos = user["repositories"]
    total_stars = sum(r["stargazerCount"] for r in repos["nodes"])
    total_repos = repos["totalCount"]
    followers = user["followers"]["totalCount"]
    commits = cc["totalCommitContributions"]
    prs = cc["totalPullRequestContributions"]

    lang_counts = {}
    for r in repos["nodes"]:
        pl = r["primaryLanguage"]
        if pl and pl["name"]:
            lang_counts[pl["name"]] = lang_counts.get(pl["name"], 0) + 1

    sorted_langs = sorted(lang_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    total_l = max(1, sum(v for _, v in sorted_langs))
    palette = ["#FACC15", "#38BDF8", "#0EA5E9", "#10B981", "#A855F7"]

    lang_bars = []
    for idx, (lname, lval) in enumerate(sorted_langs):
        pct = round((lval / total_l) * 100, 1)
        bar_w = max(8.0, (lval / total_l) * 340.0 * 0.82)
        y_off = 58 + idx * 28
        col = palette[idx % len(palette)]
        b_delay = round(0.15 + idx * 0.12, 2)
        lang_bars.append(
            f'<text x="24" y="{y_off}" fill="#E2E8F0" font-family="ui-monospace, monospace" font-size="12" font-weight="600">{lname}</text>'
            f'<text x="465" y="{y_off}" text-anchor="end" fill="{col}" font-family="ui-monospace, monospace" font-size="12" font-weight="700">{pct}%</text>'
            f'<rect x="125" y="{y_off-10}" width="280" height="8" rx="4" fill="#1E293B"/>'
            f'<rect x="125" y="{y_off-10}" width="0" height="8" rx="4" fill="{col}">'
            f'<animate attributeName="width" values="0;{bar_w:.1f}" dur="1.1s" begin="{b_delay}s" calcMode="spline" keyTimes="0;1" keySplines="0.16 1 0.3 1" fill="freeze"/></rect>'
        )

    if not lang_bars:
        lang_bars.append('<text x="24" y="80" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="12">Ready to track repository languages...</text>')

    return f"""<svg width="100%" viewBox="0 0 1200 225" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="panelGrad" x1="0" y1="0" x2="600" y2="210" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#091526"/><stop offset="100%" stop-color="#050811"/>
    </linearGradient>
    <linearGradient id="edgeCyan" x1="0" y1="0" x2="560" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#003C71"/><stop offset="50%" stop-color="#38BDF8"/><stop offset="100%" stop-color="#FACC15"/>
    </linearGradient>
  </defs>

  <g opacity="0">
    <animate attributeName="opacity" values="0;1" dur="0.7s" fill="freeze"/>
    <animateTransform attributeName="transform" type="translate" values="24,24; 24,12" dur="0.75s" calcMode="spline" keyTimes="0;1" keySplines="0.16 1 0.3 1" fill="freeze"/>
    <rect x="8" y="8" width="556" height="196" rx="14" fill="#003C71" fill-opacity="0.35" stroke="#0284C7" stroke-opacity="0.4"/>
    <rect width="556" height="196" rx="14" fill="url(#panelGrad)" stroke="url(#edgeCyan)" stroke-width="1.3"/>
    <text x="24" y="32" fill="#FACC15" font-family="ui-monospace, monospace" font-size="13" font-weight="700" letter-spacing="1.4">⚡ LIVE GITHUB TELEMETRY</text>

    <g transform="translate(24, 54)">
      <rect width="244" height="54" rx="10" fill="#0F172A" stroke="#1E293B"/>
      <text x="16" y="21" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="11">COMMITS (YEAR)</text>
      <text x="16" y="42" fill="#38BDF8" font-family="ui-monospace, monospace" font-size="18" font-weight="700">{commits}</text>

      <rect x="260" width="244" height="54" rx="10" fill="#0F172A" stroke="#1E293B"/>
      <text x="276" y="21" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="11">REPOSITORIES / STARS</text>
      <text x="276" y="42" fill="#FACC15" font-family="ui-monospace, monospace" font-size="18" font-weight="700">{total_repos} / {total_stars} ★</text>

      <rect y="66" width="244" height="54" rx="10" fill="#0F172A" stroke="#1E293B"/>
      <text x="16" y="87" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="11">PULL REQUESTS</text>
      <text x="16" y="108" fill="#10B981" font-family="ui-monospace, monospace" font-size="18" font-weight="700">{prs}</text>

      <rect x="260" y="66" width="244" height="54" rx="10" fill="#0F172A" stroke="#1E293B"/>
      <text x="276" y="87" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="11">NETWORK FOLLOWERS</text>
      <text x="276" y="108" fill="#E2E8F0" font-family="ui-monospace, monospace" font-size="18" font-weight="700">{followers}</text>
    </g>
  </g>

  <g opacity="0">
    <animate attributeName="opacity" values="0;1" dur="0.7s" begin="0.15s" fill="freeze"/>
    <animateTransform attributeName="transform" type="translate" values="612,24; 612,12" dur="0.75s" begin="0.15s" calcMode="spline" keyTimes="0;1" keySplines="0.16 1 0.3 1" fill="freeze"/>
    <rect x="8" y="8" width="556" height="196" rx="14" fill="#003C71" fill-opacity="0.35" stroke="#FACC15" stroke-opacity="0.35"/>
    <rect width="556" height="196" rx="14" fill="url(#panelGrad)" stroke="url(#edgeCyan)" stroke-width="1.3"/>
    <text x="24" y="32" fill="#38BDF8" font-family="ui-monospace, monospace" font-size="13" font-weight="700" letter-spacing="1.4">🧬 LANGUAGE DISTRIBUTION MATRIX</text>
    {''.join(lang_bars)}
  </g>
</svg>
"""

if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    user_data = fetch_github_data()
    with open(os.path.join(OUT_DIR, "3d-holo-contrib.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(build_3d_terrain_svg(user_data))
    with open(os.path.join(OUT_DIR, "3d-telemetry.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(build_3d_telemetry_svg(user_data))