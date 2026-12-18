#!/usr/bin/env python3
"""Fetch WARNO Steam news and create a searchable, tag-filterable HTML index.

Run: python3 warno_devblogs.py [--output-dir site] [--count 100]
Requires only the Python standard library.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import sys
import time
import unicodedata
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

APP_ID = 1611600
API_URL = "https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/"
STEAM_HUB = f"https://store.steampowered.com/news/app/{APP_ID}"
# Canonical division tags, transcribed from the WARYES divisions catalog.
# This is deliberately data, not a broad regex, so tags remain stable across runs.
DIVISIONS = [
    "1 CANADIAN DIVISION", "1. LUFTLANDE-DIVISION", "1ST ARMOURED DIVISION",
    "1ST CAVALRY DIVISION", "2ND INFANTRY DIVISION", "2ND MARINE DIVISION",
    "2ND PANZERGRENADIER DIVISION", "3RD ARMORED DIVISION", "4E DIVISIE",
    "4E DIVISION BLINDEE", "4TH ARMOURED DIVISION", "4TH MARINE DIVISION",
    "4TH MOTORIZED RIFLE DIVISION", "5E DIVISION BLINDEE", "5TH PANZER DIVISION",
    "6E DIVISION LEGERE BLINDEE", "6TH INFANTRY DIVISION (LIGHT)",
    "6TH GUARDS MOTOR RIFLE BRIGADE", "7TH PANZER DIVISION",
    "7TH INFANTRY DIVISION (LIGHT)", "8TH INFANTRY DIVISION (MECH.)",
    "9TH INFANTRY DIVISION (MOT.)", "9TH PANZER DIVISION",
    "11E DIVISION PARACHUTISTE", "11TH ARM. CAVALRY REGT.",
    "11TH ARM. CAVALRY REGIMENT", "16DE PANTSERDIVISIE", "19TH MOTOSTRELECKA DIVIZE",
    "20. MOT.-SCHUTZEN-DIVISION", "20TH TANK DIVISION", "24TH INFANTRY DIVISION (MECH.)",
    "25-YA TANK. DIV.", "25TH TANK DIVISION", "27-YA GV. MOTOSTRELK. DIV.",
    "27TH GUARDS MOTOR RIFLE DIVISION", "35TH INFANTRY DIVISION (MECH.)",
    "35TH GUARDS AIR ASSAULT BRIGADE", "39-YA GV. MOTOSTRELK. DIV.",
    "39TH GUARDS MOTOR RIFLE DIVISION", "56TH GUARDS AIR ASSAULT BRIGADE",
    "71-YA ZAP. TANK. DIV.", "76TH GUARDS AIRBORNE DIVISION",
    "79TH GUARDS TANK DIVISION", "82ND AIRBORNE DIVISION", "101ST AIRBORNE DIVISION",
    "119-Y OTD. TANK. POLK", "119TH INDEPENDENT TANK REGIMENT",
    "152E DIVISION D'INFANTERIE", "157TH MOTOR RIFLE DIVISION",
    "303. TANKOVA DIVIZE", "BERLIN COMMAND", "BERLINER GRUPPIERUNG",
    "CLKA", "DIVMOB", "DON-100", "HOME DEFENCE REGION LONDON",
    "JYSKE DIVISION", "K.D.A. BEZIRK ERFURT", "KORPUS DESANTOWY",
    "MNAD", "RUGENER GRUPPIERUNG", "TERRITORIALKOMMANDO SUD",
    "VERFUGUNGSTRUPPENKOMMANDO 42", "ZONE DE DEFENSE - PARIS",
    "1ST PANZERGRENADIERDIVISION", "1ST PANZERGRENADIER DIVISION",
    "2ND MOTOSTRELECKA DIVIZE", "1-YA GV. MOTOSTRELK. DIV.",
    "1-YA GV. TANK. DIV.", "2-YA GV. MOTOSTRELK. DIV.",
    "4 DYWIZJA ZMECHANIZOWANA", "20 WARSZAWSKA DYWIZJA PANCERNA",
    "16E DIVISION MECANISEE", "DIVISION ACORZANDA BRUNETE",
    "DIVISION MOBILISATION", "1ST TANKOVA DIVIZE", "303RD TANKOVA DIVIZE",
    "2-YA TAMANSKAYA GV. MOTOSTRELK. DIV.", "1-YA GVARDEYSKAYA PROLETARSKAYA MOTOSTRELKOVAYA DIVIZIYA",
    "DIVISION MECANIZADA GUZMAN EL BUENO N. 2", "M.T.T.", "26TH INFANTRY DIVISION",
]

# Steam's complete DLC product names as of the source-page review.
DLC_TAGS = [
    "Tropic Storm", "Nemesis #9 - Havana Sunrise", "LANDJUT", "Expansion Pass",
    "SOUTHAG", "Nemesis #8 - School's Out!", "Nemesis #7 - State of Emergency",
    "Nemesis #6 - The Magdeburg Counterstrike", "Nemesis #5 - Southern Flank",
    "Nemesis #4 - Capital Defence", "Nemesis #3 - Homefront", "NORTHAG",
    "RP #11 - Low Countries' Lions", "Early Access Pack", "Nemesis #1 - Air Assault",
    "Nemesis #2 - Plateau d'Albion", "Digital Guides", "Reinforcement Pack #1",
    "Reinforcement Pack #2 - Railway", "Reinforcement Pack #3 - Stoneware",
    "Reinforcement Pack #4 - Albion Map", "RP #5 - Valley and Factory",
    "RP #6 - Kreide", "RP #7 - Cliff", "RP #8 - Ohmen", "RP #9 - Surrounded",
    "RP #10 - Eiche",
]

# Map each DLC division to the canonical Steam DLC tag. Base-game divisions are omitted.
DIVISION_DLC = {
    "1 CANADIAN DIVISION": "SOUTHAG",
    "DIVISION MECANIZADA GUZMAN EL BUENO N. 2": "Nemesis #5 - Southern Flank",
    "2ND MOTOSTRELECKA DIVIZE": "Nemesis #5 - Southern Flank",
    "1ST CAVALRY DIVISION": "Nemesis #6 - The Magdeburg Counterstrike",
    "1-YA GVARDEYSKAYA PROLETARSKAYA MOTOSTRELKOVAYA DIVIZIYA": "Nemesis #6 - The Magdeburg Counterstrike",
    "ZONE DE DEFENSE - PARIS": "Nemesis #7 - State of Emergency",
    "DON-100": "Nemesis #7 - State of Emergency",
    "VERFUGUNGSTRUPPENKOMMANDO 42": "Nemesis #8 - School's Out!",
    "71-YA ZAP. TANK. DIV.": "Nemesis #8 - School's Out!",
    "M.T.T.": "Nemesis #9 - Havana Sunrise",
    "26TH INFANTRY DIVISION": "Nemesis #9 - Havana Sunrise",
    "JYSKE DIVISION": "LANDJUT",
    "CLKA": "RP #11 - Low Countries' Lions",
    "DIVMOB": "RP #11 - Low Countries' Lions",
    "1ST ARMOURED DIVISION": "NORTHAG",
    "2ND INFANTRY DIVISION": "NORTHAG",
    "4TH ARMOURED DIVISION": "NORTHAG",
}

DIVISION_ALIASES = {
    "8TH INFANTRY DIVISION": "8TH INFANTRY DIVISION (MECH.)",
    "8TH INFANTRY DIVISION MECHANIZED": "8TH INFANTRY DIVISION (MECH.)",
    "8TH INFANTRY DIVISION MECH": "8TH INFANTRY DIVISION (MECH.)",
    "11TH ARMORED CAVALRY REGIMENT": "11TH ARM. CAVALRY REGT.",
    "11TH ARMORED CAVALRY": "11TH ARM. CAVALRY REGT.",
    "71 YA ZAPASNOY TANKOVAYA DIVIZIYA": "71-YA ZAP. TANK. DIV.",
    "71 YA ZAPAS TANKOVAYA DIVIZIYA": "71-YA ZAP. TANK. DIV.",
    "2 YA TAMANSKAYA GVARDEYSKAYA MOTOSTRELKOVAYA DIVIZIYA": "2-YA TAMANSKAYA GV. MOTOSTRELK. DIV.",
    "1 YA GVARDEYSKAYA PROLETARSKAYA MOTOSTRELKOVAYA DIVIZIYA": "1-YA GVARDEYSKAYA PROLETARSKAYA MOTOSTRELKOVAYA DIVIZIYA",
    "DIVISION MECANIZADA GUZMAN EL BUENO NUMERO 2": "DIVISION MECANIZADA GUZMAN EL BUENO N. 2",
    "2 MOTOSTRELECKA DIVIZE": "2ND MOTOSTRELECKA DIVIZE",
}


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.upper().replace("’", "'"))
    value = "".join(char for char in value if not unicodedata.combining(char))
    value = re.sub(r"[^A-Z0-9]+", " ", value)
    value = re.sub(r"\b(\d+)(ST|ND|RD|TH)\b", r"\1\2", value)
    return re.sub(r"\s+", " ", value).strip()


def find_divisions(article_text: str) -> list[str]:
    """Find lexical candidates cheaply; Laya verifies whether each candidate applies."""
    text = normalize(article_text)
    article_words = set(text.split())
    generic = {"DIVISION", "BRIGADE", "REGIMENT", "BATTALION", "GROUP", "CORPS", "THE", "OF"}
    found = set()
    for canonical in DIVISIONS:
        aliases = {normalize(canonical)}
        for alias, replacement in DIVISION_ALIASES.items():
            if replacement == canonical:
                aliases.add(normalize(alias))
        for alias in aliases:
            if re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", text):
                found.add(canonical)
                break
            anchors = set(alias.split()) - generic
            shared = anchors & article_words
            if len(anchors) >= 2 and len(shared) >= 2 and len(shared) / len(anchors) >= 0.5:
                found.add(canonical)
                break
    return sorted(found)


def plain_text(markup: str) -> str:
    text = html.unescape(re.sub(r"<[^>]*>", " ", markup))
    text = re.sub(r"\[img\].*?\[/img\]", " ", text, flags=re.I | re.S)
    text = re.sub(r"\[[^\]]+\]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def steam_summary_html(markup: str, limit: int = 500) -> str:
    """Convert common Steam BBCode formatting to safe HTML for the preview."""
    source = html.unescape(re.sub(r"<[^>]*>", " ", markup))
    token_re = re.compile(
        r"\[(?P<close>/)?(?P<tag>b|i|u|s|strike|spoiler|quote|h1|h2|h3|url|"
        r"list|olist|\*|img|hr|code|noparse|video|previewimg|previewicon|"
        r"screenshot|previewyoutube|clear|p|pullquote|table|tr|th|td)"
        r"(?:[ =](?P<arg>[^\]]*))?\]", re.I
    )
    html_tags = {"b": "strong", "i": "em", "u": "u", "s": "s", "strike": "s",
                 "spoiler": "span", "quote": "blockquote", "h1": "strong",
                 "h2": "strong", "h3": "strong", "list": "ul", "olist": "ol",
                 "code": "code", "table": "table", "tr": "tr", "th": "th", "td": "td",
                 "p": "p", "pullquote": "blockquote"}
    output, stack, visible = [], [], 0

    def append_text(value: str) -> bool:
        nonlocal visible
        if not value:
            return visible >= limit
        value = re.sub(r"\s+", " ", value)
        remaining = limit - visible
        if remaining <= 0:
            return True
        clipped = value[:remaining]
        output.append(html.escape(clipped))
        visible += len(clipped)
        return len(value) > len(clipped) or visible >= limit

    cursor = 0
    for match in token_re.finditer(source):
        if visible >= limit:
            break
        if append_text(source[cursor:match.start()]):
            break
        tag = match.group("tag").lower()
        closing = bool(match.group("close"))
        argument = match.group("arg") or ""
        cursor = match.end()
        if tag == "img" and not closing:
            end = re.search(r"\[/img\]", source[cursor:], re.I)
            if end:
                image_url = source[cursor:cursor + end.start()].strip()
                if image_url.startswith("{STEAM_CLAN_IMAGE}/"):
                    image_url = "https://clan.cloudflare.steamstatic.com/images/" + image_url.split("/", 1)[1]
                parsed = urlsplit(image_url)
                if parsed.scheme == "https" and parsed.hostname and not parsed.username:
                    output.append(f'<img src="{html.escape(image_url, quote=True)}" alt="" loading="lazy" decoding="async">')
                    visible += 400
                cursor += end.end()
            continue
        if tag == "video" and not closing:
            video_url = ""
            for parameter in argument.split(";"):
                if parameter.strip().lower().startswith("mp4="):
                    video_url = parameter.split("=", 1)[1].strip()
                    break
            parsed = urlsplit(video_url)
            if video_url and parsed.scheme == "https" and parsed.hostname and not parsed.username:
                output.append(f'<video controls muted preload="none" src="{html.escape(video_url, quote=True)}"></video>')
                visible += 400
            continue
        if tag in {"previewimg", "previewicon", "screenshot", "previewyoutube"}:
            # Steam-specific gallery/video widgets need Steam's rendering service;
            # keep their human-readable caption when one is present and skip the widget syntax.
            if not closing:
                stack.append((tag, "span"))
                output.append("<span>")
            else:
                for i in range(len(stack) - 1, -1, -1):
                    if stack[i][0] == tag:
                        output.append("</span>")
                        del stack[i:]
                        break
            continue
        if tag == "hr":
            if not closing:
                output.append("<hr>")
            continue
        if tag in {"noparse", "clear"}:
            if tag == "noparse" and not closing:
                end = re.search(r"\[/noparse\]", source[cursor:], re.I)
                if end:
                    if append_text(source[cursor:cursor + end.start()]):
                        break
                    cursor += end.end()
            continue
        if tag == "*":
            if not closing:
                if stack and stack[-1][0] == "*":
                    output.append("</li>")
                    stack.pop()
                output.append("<li>")
                stack.append((tag, "li"))
            continue
        if tag == "url":
            if closing:
                for i in range(len(stack) - 1, -1, -1):
                    if stack[i][0] == "url":
                        output.append("</a>")
                        del stack[i:]
                        break
            else:
                href = argument.strip()
                if href.startswith(("https://", "http://")):
                    output.append(f'<a href="{html.escape(href, quote=True)}" rel="noopener" target="_blank">')
                    stack.append((tag, "a"))
            continue
        html_tag = html_tags.get(tag)
        if not html_tag:
            continue
        if closing:
            for i in range(len(stack) - 1, -1, -1):
                if stack[i][0] == tag:
                    while len(stack) > i:
                        _, open_tag = stack.pop()
                        output.append(f"</{open_tag}>")
                    break
        else:
            output.append(f'<{html_tag} class="spoiler">' if tag == "spoiler" else f"<{html_tag}>")
            stack.append((tag, html_tag))
    else:
        append_text(source[cursor:])
    while stack:
        _, open_tag = stack.pop()
        output.append(f"</{open_tag}>")
    if visible >= limit:
        output.append("…")
    return "".join(output)


def is_warno_announcement(item: dict) -> bool:
    """Keep first-party WARNO community announcements, discard syndicated news."""
    url = urlsplit(item.get("url", ""))
    host = url.netloc.lower().split(":", 1)[0]
    path = url.path.lower()
    if host == "steamstore-a.akamaihd.net":
        return path.startswith("/news/externalpost/steam_community_announcements/")
    if host == "store.steampowered.com":
        return path.startswith(f"/news/app/{APP_ID}/")
    if host == "steamcommunity.com":
        return path.startswith(f"/games/{APP_ID}/announcements/detail/")
    return False


def publication_date(value) -> str:
    """Accept both Steam's Unix timestamps and dates from a saved JSON export."""
    if isinstance(value, (int, float)) or str(value).isdigit():
        return dt.datetime.fromtimestamp(int(value), dt.timezone.utc).date().isoformat()
    return dt.date.fromisoformat(str(value)[:10]).isoformat()


def classify(item: dict) -> dict:
    title = item.get("title", "")
    contents = item.get("contents", "")
    if re.search(r"\b(patch|hotfix|update|changelog|balance|bug fixes)\b", title, re.I):
        post_type = "patchlog"
    elif re.search(r"\b(roadmap|development plan|what's next|coming next)\b", title, re.I):
        post_type = "roadmap"
    else:
        post_type = "other news"

    text = plain_text(contents)
    divisions = find_divisions(title + " " + text)
    dlcs = {DIVISION_DLC[name] for name in divisions if name in DIVISION_DLC}
    searchable = normalize(title + " " + text)
    for dlc in DLC_TAGS:
        # Match the distinctive product name even when an article omits the "WARNO" prefix.
        if normalize(dlc) in searchable:
            dlcs.add(dlc)

    date = publication_date(item.get("date", 0))
    return {
        "gid": item.get("gid", ""),
        "title": title,
        "url": item.get("url", STEAM_HUB),
        "date": date,
        "type": post_type,
        "divisions": divisions,
        "dlc": sorted(dlcs, key=str.casefold),
        "tags": sorted({post_type, *divisions, *dlcs}, key=str.casefold),
        "author": item.get("author", ""),
        "contents": contents,
    }


def classify_with_laya(item: dict, agent, threshold: float) -> dict:
    """Use Laya to make typed yes/no decisions for the fixed tag vocabulary."""
    title = item.get("title", "")
    contents = item.get("contents", "")
    article = plain_text(contents)
    state = {"title": title, "article": article}
    searchable = normalize(title + " " + article)
    division_candidates = find_divisions(title + " " + article)
    direct_dlc_candidates = {name for name in DLC_TAGS if normalize(name) in searchable}
    questions = {
        "article_type": {
            "type": "choice",
            "instructions": "Which category best describes the main purpose of this WARNO Steam article?",
            "criteria": {
                "patchlog": "Patch notes, hotfix, balance changes, bug fixes, or a game update.",
                "roadmap": "A roadmap or explicit plan/timeline for future development or releases.",
                "other news": "Any other announcement, preview, feature, event, or general news.",
            },
        }
    }
    division_questions = {}
    dlc_questions = {}
    for i, name in enumerate(division_candidates):
        key = f"division_{i}"
        division_questions[key] = name
        questions[key] = {
            "type": "noul",
            "instructions": (
                f"Does this article explicitly mention or substantially discuss the WARNO division "
                f"{name!r}? Count clear spelling, abbreviation, or translated-name variants. "
                "Ignore generic references to similar formations."
            ),
        }
    for i, name in enumerate(sorted(direct_dlc_candidates, key=str.casefold)):
        key = f"dlc_{i}"
        dlc_questions[key] = name
        questions[key] = {
            "type": "noul",
            "instructions": (
                f"Is this article specifically about or announcing WARNO DLC {name!r}? "
                "A passing mention is not enough."
            ),
        }

    prediction = agent.predict(state, questions)
    answers = prediction["answers"]
    post_type = answers["article_type"]["choice"]
    division_scores = {
        name: float(answers[key]["noul"])
        for key, name in division_questions.items()
    }
    dlc_scores = {
        name: float(answers[key]["noul"])
        for key, name in dlc_questions.items()
    }
    divisions = sorted(name for name, score in division_scores.items() if score >= threshold)
    dlcs = {name for name, score in dlc_scores.items() if score >= threshold}
    # A mapped division always carries its owning DLC tag, even if the article
    # discusses the division without naming the DLC product.
    dlcs.update(DIVISION_DLC[name] for name in divisions if name in DIVISION_DLC)
    return {
        "gid": item.get("gid", ""), "title": title,
        "url": item.get("url", STEAM_HUB),
        "date": publication_date(item.get("date", 0)),
        "type": post_type, "divisions": divisions,
        "dlc": sorted(dlcs, key=str.casefold),
        "tags": sorted({post_type, *divisions, *dlcs}, key=str.casefold),
        "tag_scores": {"divisions": division_scores, "dlc": dlc_scores},
        "author": item.get("author", ""), "contents": contents,
    }


def fetch_all(page_size: int, agent=None, threshold: float = 0.65) -> list[dict]:
    posts, seen, enddate = [], set(), None
    while True:
        params = {"appid": APP_ID, "count": page_size, "maxlength": 0}
        if enddate is not None:
            params["enddate"] = enddate
        request = Request(API_URL + "?" + urlencode(params), headers={"User-Agent": "WARNODevblogsIndex/1.0"})
        with urlopen(request, timeout=30) as response:
            batch = json.load(response).get("appnews", {}).get("newsitems", [])
        fresh = [post for post in batch if post.get("gid") not in seen]
        if not fresh:
            break
        for post in fresh:
            seen.add(post.get("gid"))
            if is_warno_announcement(post):
                posts.append(classify_with_laya(post, agent, threshold) if agent else classify(post))
        if len(batch) < page_size:
            break
        oldest = min(int(post.get("date", 0)) for post in batch)
        if enddate is not None and oldest >= enddate:
            break
        enddate = oldest
        time.sleep(0.15)
    return sorted(posts, key=lambda post: (post["date"], post["title"]), reverse=True)


PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>WARNO Devblogs Index</title>
<style>
body{font:16px/1.5 system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#20242a}
h1{margin-bottom:.2rem}.muted{color:#667085}.controls{display:flex;flex-wrap:wrap;gap:.7rem;margin:1.5rem 0}
input,select{font:inherit;padding:.55rem;border:1px solid #aaa;border-radius:6px}
.card{border:1px solid #ddd;border-radius:8px;padding:1rem;margin:.75rem 0}.card h2{font-size:1.15rem;margin:0 0 .4rem}
.tags{display:flex;flex-wrap:wrap;gap:.35rem;margin-top:.6rem}.tag{background:#edf1f5;border-radius:99px;padding:.1rem .55rem;font-size:.85rem}
.summary img,.summary video{max-width:100%;max-height:180px;height:auto;object-fit:contain;vertical-align:middle}.summary blockquote{margin:.5rem 0;padding-left:.8rem;border-left:3px solid #ccd2da}
.hidden{display:none}a{color:#1454a0}
</style>
<h1>WARNO Devblogs Index</h1><p class="muted">Generated __GENERATED__. Filter by title, division, article type, or DLC.</p>
<div class="controls"><input id="q" type="search" placeholder="Search title and tags">
<select id="type"><option value="">All types</option><option>patchlog</option><option>roadmap</option><option>other news</option></select>
<input id="tagSearch" type="search" placeholder="Find a tag">
<select id="tags" multiple size="8" aria-label="Select one or more tags">__TAGS__</select></div><p id="count"></p><main>__CARDS__</main>
<script>
const q=document.getElementById('q'),type=document.getElementById('type'),tags=document.getElementById('tags'),tagSearch=document.getElementById('tagSearch'),cards=[...document.querySelectorAll('.card')];
function filter(){let n=0;const selected=[...tags.selectedOptions].map(x=>x.value);for(const c of cards){const have=c.dataset.tags.split('|');
const ok=(!q.value||c.dataset.search.includes(q.value.toLowerCase()))&&(!type.value||c.dataset.type===type.value)&&selected.every(tag=>have.includes(tag));
c.classList.toggle('hidden',!ok);if(ok)n++}document.getElementById('count').textContent=n+' articles'}
tagSearch.addEventListener('input',()=>{const s=tagSearch.value.toLowerCase();for(const o of tags.options)o.hidden=!o.text.toLowerCase().includes(s)});
[q,type,tags].forEach(x=>x.addEventListener('input',filter));filter();
</script></html>"""


def render(posts: list[dict]) -> str:
    all_tags = sorted({tag for post in posts for tag in post["tags"]}, key=str.casefold)

    def options(values):
        return "".join(f'<option value="{html.escape(v, quote=True)}">{html.escape(v)}</option>' for v in values)

    cards = []
    for post in posts:
        tags = post["tags"]
        visible_text = steam_summary_html(post["contents"], 500)
        card = (
            f'<article class="card" data-type="{html.escape(post["type"], quote=True)}" '
            f'data-divisions="{html.escape("|".join(post["divisions"]), quote=True)}" '
            f'data-dlcs="{html.escape("|".join(post["dlc"]), quote=True)}" '
            f'data-tags="{html.escape("|".join(tags), quote=True)}" '
            f'data-search="{html.escape((post["title"] + " " + " ".join(tags)).casefold(), quote=True)}">'
            f'<h2><a href="{html.escape(post["url"], quote=True)}" target="_blank" rel="noopener">'
            f'{html.escape(post["title"])}</a></h2><div class="muted">{post["date"]}</div><div class="tags">'
            + "".join(f'<span class="tag">{html.escape(tag)}</span>' for tag in tags)
            + f'</div><div class="summary">{visible_text}</div></article>'
        )
        cards.append(card)
    generated = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return PAGE.replace("__GENERATED__", generated).replace("__TAGS__", options(all_tags)).replace("__CARDS__", "\n".join(cards))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("site"))
    parser.add_argument("--count", type=int, default=100, help="posts requested per API page (1-100)")
    parser.add_argument("--tagger", choices=("laya", "heuristic"), default="laya",
                        help="tag articles with local Laya decisions (default) or the heuristic fallback")
    parser.add_argument("--tag-threshold", type=float, default=0.65,
                        help="minimum Laya yes-probability for a tag (default: 0.65)")
    args = parser.parse_args()
    if not 1 <= args.count <= 100:
        parser.error("--count must be between 1 and 100")
    if not 0.0 <= args.tag_threshold <= 1.0:
        parser.error("--tag-threshold must be between 0 and 1")
    agent = None
    if args.tagger == "laya":
        try:
            import laya
        except ImportError:
            print("Laya is not installed. See README.md for the uv setup commands.", file=sys.stderr)
            return 1
        print("Loading Laya model (first run downloads model weights)...", file=sys.stderr)
        agent = laya.Agent()
    try:
        posts = fetch_all(args.count, agent, args.tag_threshold)
    except (HTTPError, URLError, TimeoutError, ValueError) as error:
        print(f"Steam news fetch failed: {error}", file=sys.stderr)
        return 1
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "index.html").write_text(render(posts), encoding="utf-8")
    data = {"appid": APP_ID, "source": STEAM_HUB,
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "articles": posts}
    (args.output_dir / "articles.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(posts)} articles to {args.output_dir}/index.html and articles.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
