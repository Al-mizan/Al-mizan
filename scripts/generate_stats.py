#!/usr/bin/env python3
"""Generate local GitHub stats and top-languages SVG cards for Al-mizan."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
from typing import Any
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

OWNER = "Al-mizan"
API_BASE = "https://api.github.com"
GRAPHQL_URL = f"{API_BASE}/graphql"
OUT_DIR = Path(__file__).resolve().parent.parent / "assets"

FONT_STACK = '-apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif'
ACCENT_COLOR = "#1F5A9C"
TEXT_COLOR = "#64748B"

CARD_WIDTH = 400
CARD_HEIGHT = 176
TOP_LANGS_COUNT = 6

# Standard GitHub Linguist colors.
LANGUAGE_COLORS: dict[str, str] = {
    "Assembly": "#6E4C13",
    "Astro": "#ff5a03",
    "Batchfile": "#C1F12E",
    "C": "#555555",
    "C#": "#178600",
    "C++": "#f34b7d",
    "CMake": "#DA3434",
    "CSS": "#663399",
    "Dart": "#00B4AB",
    "Dockerfile": "#384d54",
    "Elixir": "#6e4a7e",
    "GLSL": "#5686a5",
    "Go": "#00ADD8",
    "GraphQL": "#e10098",
    "Groovy": "#4298b8",
    "HCL": "#844FBA",
    "HTML": "#e34c26",
    "Haskell": "#5e5086",
    "Java": "#b07219",
    "JavaScript": "#f1e05a",
    "Jupyter Notebook": "#DA5B0B",
    "Kotlin": "#A97BFF",
    "Lua": "#000080",
    "MATLAB": "#e16737",
    "MDX": "#fcb32c",
    "Makefile": "#427819",
    "Markdown": "#083fa1",
    "Nix": "#7e7eff",
    "Objective-C": "#438eff",
    "PHP": "#4F5D95",
    "PLpgSQL": "#336790",
    "Perl": "#0298c3",
    "PowerShell": "#012456",
    "Prisma": "#0C344B",
    "Python": "#3572A5",
    "R": "#198CE7",
    "Ruby": "#701516",
    "Rust": "#dea584",
    "SCSS": "#c6538c",
    "SQL": "#e38c00",
    "Scala": "#c22d40",
    "Shell": "#89e051",
    "Solidity": "#AA6746",
    "Svelte": "#ff3e00",
    "Swift": "#F05138",
    "TeX": "#3D6117",
    "TypeScript": "#3178c6",
    "Vue": "#41b883",
    "YAML": "#cb171e",
    "Zig": "#ec915c",
}

# Crisp 16x16 Octicon-style paths tinted with ACCENT_COLOR.
ICONS: dict[str, str] = {
    "repos": (
        '<path d="M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8Z"/>'
    ),
    "stars": (
        '<path d="M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Zm0 2.445L6.615 5.5a.75.75 0 0 1-.564.41l-3.097.45 2.24 2.184a.75.75 0 0 1 .216.664l-.528 3.084 2.769-1.456a.75.75 0 0 1 .698 0l2.77 1.456-.53-3.084a.75.75 0 0 1 .216-.664l2.24-2.183-3.096-.45a.75.75 0 0 1-.564-.41L8 2.694Z"/>'
    ),
    "forks": (
        '<path d="M5 5.372v.878c0 .414.336.75.75.75h4.5a.75.75 0 0 0 .75-.75v-.878a2.25 2.25 0 1 1 1.5 0v.878a2.25 2.25 0 0 1-2.25 2.25h-1.5v2.128a2.251 2.251 0 1 1-1.5 0V8.5h-1.5A2.25 2.25 0 0 1 3.5 6.25v-.878a2.25 2.25 0 1 1 1.5 0ZM5 3.25a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Zm6.75.75a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5Zm-3 8.75a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Z"/>'
    ),
    "followers": (
        '<path d="M2 5.5a3.5 3.5 0 1 1 5.898 2.549 5.508 5.508 0 0 1 3.034 4.084.75.75 0 1 1-1.482.235 4 4 0 0 0-7.9 0 .75.75 0 0 1-1.482-.236A5.507 5.507 0 0 1 3.102 8.05 3.493 3.493 0 0 1 2 5.5ZM11 4a3.001 3.001 0 0 1 2.22 5.018 5.01 5.01 0 0 1 2.56 3.012.749.749 0 0 1-.885.954.752.752 0 0 1-.549-.514 3.507 3.507 0 0 0-2.522-2.372.75.75 0 0 1-.574-.73v-.352a.75.75 0 0 1 .416-.672A1.5 1.5 0 0 0 11 5.5.75.75 0 0 1 11 4Zm-5.5-.5a2 2 0 1 0-.001 3.999A2 2 0 0 0 5.5 3.5Z"/>'
    ),
    "commits": (
        '<path d="M11.93 8.5a4.002 4.002 0 0 1-7.86 0H.75a.75.75 0 0 1 0-1.5h3.32a4.002 4.002 0 0 1 7.86 0h3.32a.75.75 0 0 1 0 1.5Zm-1.43-.75a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Z"/>'
    ),
}


def api_headers(token: str | None) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{OWNER}-stats-generator",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def get_json(url: str, token: str | None) -> Any:
    req = urllib.request.Request(url, headers=api_headers(token))
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_owned_public_repos(token: str | None) -> list[dict[str, Any]]:
    repos: list[dict[str, Any]] = []
    page = 1
    while True:
        url = f"{API_BASE}/users/{OWNER}/repos?type=owner&per_page=100&page={page}"
        batch = get_json(url, token)
        if not batch:
            break
        for repo in batch:
            if repo.get("private") or repo.get("fork"):
                continue
            repos.append(
                {
                    "name": repo["name"],
                    "stargazers_count": int(repo.get("stargazers_count") or 0),
                    "forks_count": int(repo.get("forks_count") or 0),
                    "archived": bool(repo.get("archived")),
                }
            )
        if len(batch) < 100:
            break
        page += 1
    return repos


def fetch_languages(repos: list[dict[str, Any]], token: str | None) -> dict[str, int]:
    totals: dict[str, int] = {}
    for repo in repos:
        name = repo["name"]
        if name.lower() == OWNER.lower():
            continue
        url = f"{API_BASE}/repos/{OWNER}/{name}/languages"
        langs = get_json(url, token)
        for lang, num_bytes in langs.items():
            totals[lang] = totals.get(lang, 0) + int(num_bytes)
    return totals


def fetch_commits_1y(token: str | None) -> int | None:
    if not token:
        return None
    payload = json.dumps(
        {
            "query": (
                "query($login: String!) {"
                "  user(login: $login) {"
                "    contributionsCollection {"
                "      totalCommitContributions"
                "    }"
                "  }"
                "}"
            ),
            "variables": {"login": OWNER},
        }
    ).encode("utf-8")
    headers = api_headers(token)
    headers["Content-Type"] = "application/json"
    req = urllib.request.Request(GRAPHQL_URL, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            print(f"Skipping 1y commit count (GraphQL HTTP {exc.code})", file=sys.stderr)
            return None
        print(f"Skipping 1y commit count (GraphQL HTTP {exc.code})", file=sys.stderr)
        return None
    except Exception as exc:  # pragma: no cover - defensive network guard
        print(f"Skipping 1y commit count ({exc})", file=sys.stderr)
        return None

    if data.get("errors"):
        print(f"Skipping 1y commit count (GraphQL errors: {data['errors']})", file=sys.stderr)
        return None

    try:
        value = data["data"]["user"]["contributionsCollection"]["totalCommitContributions"]
        return int(value) if value is not None else None
    except (KeyError, TypeError, ValueError):
        return None


def fmt_int(value: int) -> str:
    return f"{value:,}"


def build_stats_svg(
    public_repos: int,
    total_stars: int,
    total_forks: int,
    followers: int,
    commits_1y: int | None,
    updated_date: str,
) -> str:
    rows: list[tuple[str, str, str]] = [
        ("repos", "Public Repos", fmt_int(public_repos)),
        ("stars", "Total Stars", fmt_int(total_stars)),
        ("forks", "Total Forks", fmt_int(total_forks)),
        ("followers", "Followers", fmt_int(followers)),
    ]
    if commits_1y is not None:
        rows.append(("commits", "Commits (1y)", fmt_int(commits_1y)))

    if len(rows) == 5:
        y_positions = [59, 79, 99, 119, 139]
    else:
        y_positions = [64, 88, 112, 136]

    desc = ", ".join(f"{label}: {value}" for _, label, value in rows)
    row_elements: list[str] = []
    for (icon_key, label, value), y in zip(rows, y_positions):
        row_elements.append(
            f'  <g class="row">'
            f'<g transform="translate(20, {y - 11}) scale(0.8125)" fill="{ACCENT_COLOR}">{ICONS[icon_key]}</g>'
            f'<text x="41" y="{y}" font-size="12" font-weight="500" fill="{TEXT_COLOR}">{escape(label)}</text>'
            f'<text x="380" y="{y}" text-anchor="end" font-size="12.5" font-weight="700" fill="{TEXT_COLOR}">{escape(value)}</text>'
            f'</g>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_WIDTH}" height="{CARD_HEIGHT}" '
        f'viewBox="0 0 {CARD_WIDTH} {CARD_HEIGHT}" role="img" '
        f'aria-labelledby="stats-title stats-desc">\n'
        f'  <title id="stats-title">{escape(OWNER)} GitHub Stats</title>\n'
        f'  <desc id="stats-desc">{escape(desc)}. Updated {escape(updated_date)} UTC.</desc>\n'
        f'  <style>\n'
        f'    text {{ font-family: {FONT_STACK}; }}\n'
        f'  </style>\n'
        f'  <rect x="0.5" y="0.5" width="{CARD_WIDTH - 1}" height="{CARD_HEIGHT - 1}" rx="8" '
        f'fill="none" stroke="{TEXT_COLOR}" stroke-opacity="0.25" stroke-width="1" />\n'
        f'  <text x="20" y="29" font-size="14" font-weight="600" fill="{ACCENT_COLOR}">'
        f'{escape(OWNER)}\'s GitHub Stats</text>\n'
        f'  <line x1="20" y1="39" x2="{CARD_WIDTH - 20}" y2="39" '
        f'stroke="{TEXT_COLOR}" stroke-opacity="0.18" stroke-width="1" />\n'
        + "\n".join(row_elements)
        + "\n"
        f'  <text x="{CARD_WIDTH - 20}" y="162" text-anchor="end" font-size="10" '
        f'fill="{TEXT_COLOR}" fill-opacity="0.85">Updated {escape(updated_date)} UTC</text>\n'
        f'</svg>\n'
    )


def build_top_langs_svg(language_bytes: dict[str, int]) -> str:
    sorted_langs = sorted(language_bytes.items(), key=lambda item: (-item[1], item[0].lower()))
    total_unique = len(sorted_langs)
    top_langs = sorted_langs[:TOP_LANGS_COUNT]
    top_total = sum(size for _, size in top_langs)

    if not top_langs or top_total <= 0:
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_WIDTH}" height="{CARD_HEIGHT}" '
            f'viewBox="0 0 {CARD_WIDTH} {CARD_HEIGHT}" role="img" '
            f'aria-labelledby="langs-title langs-desc">\n'
            f'  <title id="langs-title">Top Languages</title>\n'
            f'  <desc id="langs-desc">No language data available for {escape(OWNER)}.</desc>\n'
            f'  <style>\n'
            f'    text {{ font-family: {FONT_STACK}; }}\n'
            f'  </style>\n'
            f'  <rect x="0.5" y="0.5" width="{CARD_WIDTH - 1}" height="{CARD_HEIGHT - 1}" rx="8" '
            f'fill="none" stroke="{TEXT_COLOR}" stroke-opacity="0.25" stroke-width="1" />\n'
            f'  <text x="20" y="29" font-size="14" font-weight="600" fill="{ACCENT_COLOR}">Top Languages</text>\n'
            f'  <line x1="20" y1="39" x2="{CARD_WIDTH - 20}" y2="39" '
            f'stroke="{TEXT_COLOR}" stroke-opacity="0.18" stroke-width="1" />\n'
            f'  <text x="20" y="96" font-size="12" fill="{TEXT_COLOR}">No language data available</text>\n'
            f'</svg>\n'
        )

    bar_x = 20
    bar_y = 54
    bar_w = CARD_WIDTH - 40
    bar_h = 10

    bar_rects: list[str] = []
    legend_items: list[str] = []
    desc_parts: list[str] = []

    cursor_x = float(bar_x)
    for idx, (lang, size) in enumerate(top_langs):
        pct = (size / top_total) * 100.0
        color = LANGUAGE_COLORS.get(lang, ACCENT_COLOR)
        if idx == len(top_langs) - 1:
            seg_w = max(0.0, (bar_x + bar_w) - cursor_x)
        else:
            seg_w = (size / top_total) * bar_w
        bar_rects.append(
            f'    <rect x="{cursor_x:.2f}" y="{bar_y}" width="{seg_w:.2f}" height="{bar_h}" fill="{color}" />'
        )
        cursor_x += seg_w

        col = idx % 2
        row = idx // 2
        col_x = 20 if col == 0 else 212
        val_x = 188 if col == 0 else 380
        y = 90 + row * 24
        pct_text = f"{pct:.1f}%"
        desc_parts.append(f"{lang} {pct_text}")

        legend_items.append(
            f'  <g>'
            f'<circle cx="{col_x + 4.5:.1f}" cy="{y - 3.8:.1f}" r="4.2" fill="{color}" />'
            f'<text x="{col_x + 15}" y="{y}" font-size="11.5" font-weight="500" fill="{TEXT_COLOR}">{escape(lang)}</text>'
            f'<text x="{val_x}" y="{y}" text-anchor="end" font-size="11" font-weight="600" fill="{TEXT_COLOR}">{pct_text}</text>'
            f'</g>'
        )

    footer = (
        f"Top {len(top_langs)} of {total_unique} languages · excludes profile repo"
        if total_unique > len(top_langs)
        else f"{len(top_langs)} languages · excludes profile repo"
    )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_WIDTH}" height="{CARD_HEIGHT}" '
        f'viewBox="0 0 {CARD_WIDTH} {CARD_HEIGHT}" role="img" '
        f'aria-labelledby="langs-title langs-desc">\n'
        f'  <title id="langs-title">Top Languages</title>\n'
        f'  <desc id="langs-desc">{escape(", ".join(desc_parts))}.</desc>\n'
        f'  <style>\n'
        f'    text {{ font-family: {FONT_STACK}; }}\n'
        f'  </style>\n'
        f'  <defs>\n'
        f'    <clipPath id="top-langs-bar">\n'
        f'      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5" />\n'
        f'    </clipPath>\n'
        f'  </defs>\n'
        f'  <rect x="0.5" y="0.5" width="{CARD_WIDTH - 1}" height="{CARD_HEIGHT - 1}" rx="8" '
        f'fill="none" stroke="{TEXT_COLOR}" stroke-opacity="0.25" stroke-width="1" />\n'
        f'  <text x="20" y="29" font-size="14" font-weight="600" fill="{ACCENT_COLOR}">Top Languages</text>\n'
        f'  <line x1="20" y1="39" x2="{CARD_WIDTH - 20}" y2="39" '
        f'stroke="{TEXT_COLOR}" stroke-opacity="0.18" stroke-width="1" />\n'
        f'  <g clip-path="url(#top-langs-bar)">\n'
        + "\n".join(bar_rects)
        + "\n"
        f'  </g>\n'
        + "\n".join(legend_items)
        + "\n"
        f'  <text x="{CARD_WIDTH - 20}" y="162" text-anchor="end" font-size="10" '
        f'fill="{TEXT_COLOR}" fill-opacity="0.85">{escape(footer)}</text>\n'
        f'</svg>\n'
    )


def validate_and_write(path: Path, svg_content: str) -> None:
    ET.fromstring(svg_content)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg_content, encoding="utf-8")


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or None

    user = get_json(f"{API_BASE}/users/{OWNER}", token)
    public_repos = int(user.get("public_repos") or 0)
    followers = int(user.get("followers") or 0)

    repos = fetch_owned_public_repos(token)
    total_stars = sum(repo["stargazers_count"] for repo in repos)
    total_forks = sum(repo["forks_count"] for repo in repos)
    archived_count = sum(1 for repo in repos if repo["archived"])

    language_bytes = fetch_languages(repos, token)
    commits_1y = fetch_commits_1y(token)
    updated_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    stats_svg = build_stats_svg(
        public_repos=public_repos,
        total_stars=total_stars,
        total_forks=total_forks,
        followers=followers,
        commits_1y=commits_1y,
        updated_date=updated_date,
    )
    langs_svg = build_top_langs_svg(language_bytes)

    validate_and_write(OUT_DIR / "stats.svg", stats_svg)
    validate_and_write(OUT_DIR / "top-langs.svg", langs_svg)

    top_summary = sorted(language_bytes.items(), key=lambda item: (-item[1], item[0].lower()))[:TOP_LANGS_COUNT]
    print(
        f"Generated stats SVGs for {OWNER}: "
        f"public_repos={public_repos}, owned_non_fork_repos={len(repos)} (archived={archived_count}), "
        f"stars={total_stars}, forks={total_forks}, followers={followers}, commits_1y={commits_1y}, "
        f"top_langs={[lang for lang, _ in top_summary]}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
