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
    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks = cal["weeks"]
    total_contribs = cal["totalContributions"]
    all_days = [d for w in weeks for d in w["contributionDays"]]
    max_day = max([d["contributionCount"] for d in all_days] + [1])
    active_streak, longest_streak = compute_streaks(all_days)

    tile_w = 9.2
    tile_h = 4.7
    origin_x = 345.0
    origin_y = 158.0
    max_h = 92.0
    slab_d = 14.0

    # 3D Extruded Base Platform Coordinates
    n_w = len(weeks)
    p00 = (origin_x, origin_y - tile_h)
    p10 = (origin_x + n_w * tile_w, origin_y + (n_w - 1) * tile_h)
    p11 = (origin_x + (n_w - 7) * tile_w, origin_y + (n_w + 6) * tile_h)
    p01 = (origin_x - 7 * tile_w, origin_y + 6 * tile_h)

    base_top = f"{p00[0]:.1f},{p00[1]:.1f} {p10[0]:.1f},{p10[1]:.1f} {p11[0]:.1f},{p11[1]:.1f} {p01[0]:.1f},{p01[1]:.1f}"
    base_left = f"{p01[0]:.1f},{p01[1]:.1f} {p11[0]:.1f},{p11[1]:.1f} {p11[0]:.1f},{p11[1]+slab_d:.1f} {p01[0]:.1f},{p01[1]+slab_d:.1f}"
    base_right = f"{p11[0]:.1f},{p11[1]:.1f} {p10[0]:.1f},{p10[1]:.1f} {p10[0]:.1f},{p10[1]+slab_d:.1f} {p11[0]:.1f},{p11[1]+slab_d:.1f}"

    prisms = []
    beacons = []
    peak_xy = None
    peak_cnt = -1

    for w_idx, week in enumerate(weeks):
        for d_idx, day in enumerate(week["contributionDays"]):
            cnt = day["contributionCount"]
            x = origin_x + (w_idx - d_idx) * tile_w
            y = origin_y + (w_idx + d_idx) * tile_h

            if cnt == 0:
                h = 3.0
                c_top, c_left, c_right, edge_col = "#101B2E", "#0A1220", "#070D18", "#1E293B"
            else:
                ratio = math.sqrt(cnt / max_day)
                h = 14.0 + ratio * max_h
                if ratio >= 0.72:
                    c_top, c_left, c_right, edge_col = "#FEF08A", "#EAB308", "#A16207", "#FACC15"
                elif ratio >= 0.38:
                    c_top, c_left, c_right, edge_col = "#7DD3FC", "#0284C7", "#0369A1", "#38BDF8"
                else:
                    c_top, c_left, c_right, edge_col = "#38BDF8", "#004B8D", "#002B54", "#0EA5E9"

            if cnt > peak_cnt:
                peak_cnt = cnt
                peak_xy = (x, y - h)

            wave_delay = round((w_idx * 0.04 + d_idx * 0.03), 2)
            pulse_dy = -round(min(8.5, 2.5 + (cnt / max_day) * 6.0), 1)

            top_pts = f"{x:.1f},{y-h-tile_h:.1f} {x+tile_w:.1f},{y-h:.1f} {x:.1f},{y-h+tile_h:.1f} {x-tile_w:.1f},{y-h:.1f}"
            left_pts = f"{x-tile_w:.1f},{y-h:.1f} {x:.1f},{y-h+tile_h:.1f} {x:.1f},{y+tile_h:.1f} {x-tile_w:.1f},{y:.1f}"
            right_pts = f"{x:.1f},{y-h+tile_h:.1f} {x+tile_w:.1f},{y-h:.1f} {x+tile_w:.1f},{y:.1f} {x:.1f},{y+tile_h:.1f}"

            anim = ""
            if cnt > 0:
                anim = (
                    f'<animateTransform attributeName="transform" type="translate" '
                    f'values="0,20; 0,{pulse_dy}; 0,0" dur="3.4s" begin="{wave_delay}s" '
                    f'calcMode="spline" keyTimes="0;0.45;1" keySplines="0.16 1 0.3 1; 0.4 0 0.2 1" repeatCount="indefinite"/>'
                )

            ridge = ""
            if cnt > 0:
                ridge = f'<line x1="{x:.1f}" y1="{y-h+tile_h:.1f}" x2="{x:.1f}" y2="{y+tile_h:.1f}" stroke="{edge_col}" stroke-width="0.7" stroke-opacity="0.85"/>'

            prisms.append(
                f'<g>{anim}'
                f'<polygon points="{left_pts}" fill="{c_left}" stroke="#050912" stroke-width="0.35"/>'
                f'<polygon points="{right_pts}" fill="{c_right}" stroke="#050912" stroke-width="0.35"/>'
                f'<polygon points="{top_pts}" fill="{c_top}" stroke="{edge_col}" stroke-width="0.45"/>'
                f'{ridge}</g>'
            )

            if cnt > 0:
                beacons.append(
                    f'<g>'
                    f'<line x1="{x:.1f}" y1="{y-h:.1f}" x2="{x:.1f}" y2="{y-h-34:.1f}" stroke="#FACC15" stroke-width="1.3" stroke-opacity="0.85">'
                    f'<animate attributeName="opacity" values="0.25;1;0.25" dur="2.2s" begin="{wave_delay}s" repeatCount="indefinite"/></line>'
                    f'<circle cx="{x:.1f}" cy="{y-h-6:.1f}" r="2.4" fill="#FEF08A">'
                    f'<animateTransform attributeName="transform" type="translate" values="0,0; 0,-32" dur="2.2s" begin="{wave_delay}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="opacity" values="1;0" dur="2.2s" begin="{wave_delay}s" repeatCount="indefinite"/></circle>'
                    f'</g>'
                )

    lock_reticle = ""
    if peak_xy and peak_cnt > 0:
        px, py = peak_xy
        lock_reticle = f"""
        <g transform="translate({px:.1f}, {py-12:.1f})">
          <ellipse rx="22" ry="11" stroke="#FACC15" stroke-width="1.4" stroke-dasharray="6 4" fill="none">
            <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="8s" repeatCount="indefinite"/>
          </ellipse>
          <ellipse rx="14" ry="7" stroke="#38BDF8" stroke-width="1.2" fill="none">
            <animate attributeName="rx" values="12;18;12" dur="2s" repeatCount="indefinite"/>
            <animate attributeName="ry" values="6;9;6" dur="2s" repeatCount="indefinite"/>
          </ellipse>
          <rect x="-34" y="-32" width="68" height="18" rx="4" fill="#003C71" stroke="#FACC15" stroke-width="1"/>
          <text x="0" y="-20" text-anchor="middle" fill="#FACC15" font-family="ui-monospace, monospace" font-size="9.5" font-weight="700">PEAK: {peak_cnt}</text>
        </g>
        """

    # Top 5 Active Days Inspector Panel
    active_days = sorted([d for d in all_days if d["contributionCount"] > 0], key=lambda x: (x["contributionCount"], x["date"]), reverse=True)[:5]
    spire_rows = []
    for idx, d in enumerate(active_days):
        y_r = 165 + idx * 42
        cnt = d["contributionCount"]
        dt_str = datetime.strptime(d["date"], "%Y-%m-%d").strftime("%b %d, %Y").upper()
        bw = max(14.0, (cnt / max_day) * 145.0)
        col = "#FACC15" if idx == 0 else ("#38BDF8" if idx < 3 else "#0EA5E9")
        spire_rows.append(
            f'<g transform="translate(902, {y_r})">'
            f'<text x="0" y="0" fill="#E2E8F0" font-family="ui-monospace, monospace" font-size="11" font-weight="700">#{idx+1} {dt_str}</text>'
            f'<text x="252" y="0" text-anchor="end" fill="{col}" font-family="ui-monospace, monospace" font-size="11" font-weight="700">{cnt} COMMITS</text>'
            f'<rect x="0" y="7" width="252" height="7" rx="3.5" fill="#1E293B"/>'
            f'<rect x="0" y="7" width="{bw * 1.73:.1f}" height="7" rx="3.5" fill="{col}"/>'
            f'</g>'
        )

    if not spire_rows:
        spire_rows.append('<text x="902" y="185" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="11">Awaiting initial commit telemetry...</text>')

    now_th = (datetime.now(timezone.utc) + timedelta(hours=7)).strftime("%Y-%m-%d %H:%M ICT")

    return f"""<svg width="100%" viewBox="0 0 1200 490" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="holoBg" x1="0" y1="0" x2="1200" y2="490" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#04070F"/>
      <stop offset="50%" stop-color="#091528"/>
      <stop offset="100%" stop-color="#04070F"/>
    </linearGradient>
    <linearGradient id="holoBorder" x1="0" y1="0" x2="1200" y2="490" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#003C71"/>
      <stop offset="50%" stop-color="#38BDF8" stop-opacity="0.8"/>
      <stop offset="100%" stop-color="#FACC15"/>
    </linearGradient>
    <linearGradient id="sweepBeam" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0"/>
      <stop offset="50%" stop-color="#38BDF8" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#FACC15" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="holoClip"><rect x="2" y="2" width="1196" height="486" rx="16"/></clipPath>
  </defs>

  <g clip-path="url(#holoClip)">
    <rect width="1200" height="490" fill="url(#holoBg)"/>

    <!-- Title & Sync Status -->
    <text x="32" y="38" fill="#FACC15" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="14" font-weight="700" letter-spacing="1.5">3D ISOMETRIC COMMIT CITADEL (2026 MATRIX)</text>
    <text x="32" y="58" fill="#94A3B8" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11.5">CRYSTAL TERRAIN EXTRUSION • SYNCED: {now_th}</text>

    <!-- Top Right KPI Cards -->
    <g transform="translate(745, 22)">
      <rect width="135" height="44" rx="8" fill="#003C71" fill-opacity="0.5" stroke="#38BDF8" stroke-opacity="0.5"/>
      <text x="14" y="18" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="10">TOTAL 365D</text>
      <text x="14" y="35" fill="#38BDF8" font-family="ui-monospace, monospace" font-size="16" font-weight="700">{total_contribs}</text>

      <rect x="145" width="135" height="44" rx="8" fill="#003C71" fill-opacity="0.5" stroke="#FACC15" stroke-opacity="0.5"/>
      <text x="159" y="18" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="10">PEAK DAY</text>
      <text x="159" y="35" fill="#FACC15" font-family="ui-monospace, monospace" font-size="16" font-weight="700">{max_day} commits</text>

      <rect x="290" width="135" height="44" rx="8" fill="#003C71" fill-opacity="0.5" stroke="#10B981" stroke-opacity="0.5"/>
      <text x="304" y="18" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="10">BEST STREAK</text>
      <text x="304" y="35" fill="#10B981" font-family="ui-monospace, monospace" font-size="16" font-weight="700">{longest_streak} days</text>
    </g>

    <!-- 3D Extruded Beveled Base Platform -->
    <g>
      <polygon points="{base_left}" fill="#071224" stroke="#0284C7" stroke-width="1"/>
      <polygon points="{base_right}" fill="#040B17" stroke="#FACC15" stroke-width="1" stroke-opacity="0.7"/>
      <polygon points="{base_top}" fill="#0B172A" stroke="#38BDF8" stroke-width="1.2" stroke-opacity="0.6"/>
    </g>

    <!-- Axis Coordinates -->
    <text x="365" y="138" fill="#64748B" font-family="ui-monospace, monospace" font-size="10" transform="rotate(27 365 138)">DEC ◄────────── 2026 TIMELINE ──────────► NOV / DEC</text>
    <text x="275" y="198" fill="#64748B" font-family="ui-monospace, monospace" font-size="9.5">MON-SUN</text>

    <!-- 3D Crystal Commit Prisms -->
    <g>{''.join(prisms)}</g>

    <!-- Energy Beacons & Target Reticle -->
    <g>{''.join(beacons)}</g>
    {lock_reticle}

    <!-- Holographic Sweep Beam -->
    <polygon points="280,158 345,125 410,158 345,191" fill="url(#sweepBeam)">
      <animateTransform attributeName="transform" type="translate" values="0,0; 485,248; 0,0" dur="7.5s" calcMode="spline" keyTimes="0;0.5;1" keySplines="0.45 0 0.55 1; 0.45 0 0.55 1" repeatCount="indefinite"/>
    </polygon>

    <!-- Right Side Inspector Card: Peak Commit Spires -->
    <g>
      <rect x="884" y="102" width="288" height="338" rx="14" fill="#071122" fill-opacity="0.88" stroke="#0284C7" stroke-width="1.2" stroke-opacity="0.6"/>
      <text x="902" y="130" fill="#FACC15" font-family="ui-monospace, monospace" font-size="12.5" font-weight="700" letter-spacing="1.2">⚡ PEAK COMMIT SPIRES</text>
      <line x1="902" y1="142" x2="1154" y2="142" stroke="#1E293B" stroke-width="1"/>
      {''.join(spire_rows)}
      <line x1="902" y1="382" x2="1154" y2="382" stroke="#1E293B" stroke-width="1"/>
      <text x="902" y="405" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="10.5">COMMITS: <tspan fill="#38BDF8" font-weight="700">{cc["totalCommitContributions"]}</tspan>  •  PRs: <tspan fill="#10B981" font-weight="700">{cc["totalPullRequestContributions"]}</tspan></text>
      <text x="902" y="424" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="10.5">ACTIVE STREAK: <tspan fill="#FACC15" font-weight="700">{active_streak} DAYS</tspan></text>
    </g>

    <!-- Bottom Legend -->
    <g transform="translate(32, 460)">
      <rect width="12" height="12" rx="2" fill="#004B8D"/><text x="18" y="10" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="11">ACTIVE</text>
      <rect x="75" width="12" height="12" rx="2" fill="#38BDF8"/><text x="93" y="10" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="11">SURGE</text>
      <rect x="148" width="12" height="12" rx="2" fill="#FACC15"/><text x="166" y="10" fill="#FACC15" font-family="ui-monospace, monospace" font-size="11" font-weight="700">PEAK CITADEL SPIRE + LOCK-ON</text>
    </g>
  </g>
  <rect x="2" y="2" width="1196" height="486" rx="16" stroke="url(#holoBorder)" stroke-width="1.4"/>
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