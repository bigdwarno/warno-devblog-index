#!/usr/bin/env python3
"""Fetch WARNO Steam news and create a searchable, tag-filterable HTML index.

Run: python3 warno_devblogs.py [--output-dir docs] [--count 100]
Requires a TypeSafe API key in TYPESAFE_API_KEY (or the project .env file).
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import datetime as dt
import hashlib
import html
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from dotenv import load_dotenv
from typesafe_sdk import Choice, Noul, TypeSafeClient

APP_ID = 1611600
API_URL = "https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/"
STEAM_HUB = f"https://store.steampowered.com/news/app/{APP_ID}"
TEST_ARTICLE_TITLE = "Nemesis #4: Capital Defence in Action"
TAG_THRESHOLD = 0.85
JEV_MODEL = "jev-latest"
CACHE_PATH = Path(__file__).with_name(".cache") / "jev-responses.json"
# Canonical division tags, transcribed from the WARYES divisions catalog.
# This is deliberately data, not a broad regex, so tags remain stable across runs.
DIVISIONS = [
    "1 CANADIAN DIVISION", "1. LUFTLANDE-DIVISION", "AUSTRIAN 1. PANZERGRENADIERDIVISION",
    "1ST ARMOURED DIVISION",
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

# Country membership for each canonical division tag. Multinational formations
# appear in every applicable country's list. “West Germany” and “East Germany”
# distinguish the two German states represented in WARNO.
DIVISIONS_BY_COUNTRY = {
    "United States": [
        "1ST CAVALRY DIVISION", "2ND MARINE DIVISION", "3RD ARMORED DIVISION",
        "4TH MARINE DIVISION",
        "6TH INFANTRY DIVISION (LIGHT)", "7TH INFANTRY DIVISION (LIGHT)",
        "8TH INFANTRY DIVISION (MECH.)", "9TH INFANTRY DIVISION (MOT.)",
        "11TH ARM. CAVALRY REGT.", "11TH ARM. CAVALRY REGIMENT",
        "24TH INFANTRY DIVISION (MECH.)", "35TH INFANTRY DIVISION (MECH.)",
        "82ND AIRBORNE DIVISION", "101ST AIRBORNE DIVISION",
        "BERLIN COMMAND", "MNAD",
    ],
    "Canada": ["1 CANADIAN DIVISION", "MNAD"],
    "United Kingdom": [
        "1ST ARMOURED DIVISION", "2ND INFANTRY DIVISION", "4TH ARMOURED DIVISION",
        "BERLIN COMMAND", "HOME DEFENCE REGION LONDON", "MNAD",
    ],
    "France": [
        "4E DIVISION BLINDEE", "5E DIVISION BLINDEE", "6E DIVISION LEGERE BLINDEE",
        "11E DIVISION PARACHUTISTE", "152E DIVISION D'INFANTERIE",
        "16E DIVISION MECANISEE", "ZONE DE DEFENSE - PARIS",
    ],
    "West Germany": [
        "1. LUFTLANDE-DIVISION", "1ST PANZERGRENADIERDIVISION",
        "1ST PANZERGRENADIER DIVISION", "2ND PANZERGRENADIER DIVISION",
        "20. MOT.-SCHUTZEN-DIVISION", "9TH PANZER DIVISION",
        "TERRITORIALKOMMANDO SUD", "VERFUGUNGSTRUPPENKOMMANDO 42",
    ],
    "East Germany": [
        "5TH PANZER DIVISION", "6TH GUARDS MOTOR RIFLE BRIGADE", "7TH PANZER DIVISION",
        "K.D.A. BEZIRK ERFURT", "BERLINER GRUPPIERUNG", "RUGENER GRUPPIERUNG",
        "4TH MOTORIZED RIFLE DIVISION",
    ],
    "Belgium": ["16DE PANTSERDIVISIE", "DIVMOB", "DIVISION MOBILISATION", "MNAD"],
    "Netherlands": ["4E DIVISIE", "CLKA", "MNAD"],
    "Spain": ["DIVISION ACORZANDA BRUNETE", "DIVISION MECANIZADA GUZMAN EL BUENO N. 2"],
    "Denmark": ["JYSKE DIVISION"],
    "Czechoslovakia": [
        "19TH MOTOSTRELECKA DIVIZE", "2ND MOTOSTRELECKA DIVIZE",
        "303. TANKOVA DIVIZE", "303RD TANKOVA DIVIZE", "1ST TANKOVA DIVIZE",
    ],
    "Poland": [
        "4 DYWIZJA ZMECHANIZOWANA", "20 WARSZAWSKA DYWIZJA PANCERNA",
        "KORPUS DESANTOWY",
    ],
    "Soviet Union": [
        "1-YA GV. MOTOSTRELK. DIV.", "1-YA GV. TANK. DIV.",
        "1-YA GVARDEYSKAYA PROLETARSKAYA MOTOSTRELKOVAYA DIVIZIYA",
        "2-YA GV. MOTOSTRELK. DIV.", "2-YA TAMANSKAYA GV. MOTOSTRELK. DIV.",
        "25-YA TANK. DIV.", "25TH TANK DIVISION", "27-YA GV. MOTOSTRELK. DIV.",
        "27TH GUARDS MOTOR RIFLE DIVISION", "35TH GUARDS AIR ASSAULT BRIGADE",
        "39-YA GV. MOTOSTRELK. DIV.", "39TH GUARDS MOTOR RIFLE DIVISION",
        "56TH GUARDS AIR ASSAULT BRIGADE", "71-YA ZAP. TANK. DIV.",
        "76TH GUARDS AIRBORNE DIVISION", "79TH GUARDS TANK DIVISION",
        "119TH INDEPENDENT TANK REGIMENT",
        "157TH MOTOR RIFLE DIVISION", "DON-100", "20TH TANK DIVISION",
    ],
    "Cuba": ["M.T.T.", "26TH INFANTRY DIVISION"],
    "Austria": ["AUSTRIAN 1. PANZERGRENADIERDIVISION"],
}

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


DIVISION_MATCH_ALIASES = {
    "AUSTRIAN 1. PANZERGRENADIERDIVISION": (
        "Austrian 1. Panzergrenadierdivision",
        "1. Panzergrenadierdivision",
    ),
    "2-YA TAMANSKAYA GV. MOTOSTRELK. DIV.": (
        "2-ya Tamanskaya Gvardeyskaya Motostrelkovaya Diviziya",
        "2nd Guards Tamanskaya Motor Rifle Division",
    ),
    "1-YA GV. MOTOSTRELK. DIV.": (
        "1-ya Gvardeyskaya Motostrelkovaya Diviziya",
    ),
    "1-YA GV. TANK. DIV.": ("1-ya Gvardeyskaya Tankovaya Diviziya",),
    "2-YA GV. MOTOSTRELK. DIV.": ("2-ya Gvardeyskaya Motostrelkovaya Diviziya",),
}

DIVISION_CANONICAL = {
    "11TH ARM. CAVALRY REGT.": "11TH ARM. CAVALRY REGIMENT",
    "119-Y OTD. TANK. POLK": "119TH INDEPENDENT TANK REGIMENT",
    "1ST PANZERGRENADIERDIVISION": "1ST PANZERGRENADIER DIVISION",
    "25-YA TANK. DIV.": "25TH TANK DIVISION",
    "303. TANKOVA DIVIZE": "303RD TANKOVA DIVIZE",
    "1-YA GVARDEYSKAYA PROLETARSKAYA MOTOSTRELKOVAYA DIVIZIYA": "1-YA GV. MOTOSTRELK. DIV.",
    "2-YA GV. MOTOSTRELK. DIV.": "2-YA TAMANSKAYA GV. MOTOSTRELK. DIV.",
}

_grouped_divisions = {
    DIVISION_CANONICAL.get(name, name)
    for names in DIVISIONS_BY_COUNTRY.values()
    for name in names
}
_canonical_division_names = {DIVISION_CANONICAL.get(name, name) for name in DIVISIONS}
_ungrouped_divisions = _canonical_division_names - _grouped_divisions
if _ungrouped_divisions:
    raise ValueError(f"Divisions missing country assignments: {sorted(_ungrouped_divisions)}")


def canonical_divisions() -> list[str]:
    return sorted({DIVISION_CANONICAL.get(name, name) for name in DIVISIONS}, key=str.casefold)


def division_aliases() -> dict[str, list[str]]:
    aliases: dict[str, set[str]] = {name: set() for name in canonical_divisions()}
    for name in DIVISIONS:
        canonical = DIVISION_CANONICAL.get(name, name)
        if name != canonical:
            aliases[canonical].add(name)
        aliases[canonical].update(DIVISION_MATCH_ALIASES.get(name, ()))
    return {name: sorted(values, key=str.casefold) for name, values in aliases.items()}


def article_questions() -> tuple[dict, dict[str, str], dict[str, str]]:
    """Build all judgments once; every article is then sent in one Jev request."""
    questions = {}
    division_ids, dlc_ids = {}, {}
    aliases = division_aliases()
    for index, division in enumerate(canonical_divisions()):
        question_id = f"division_{index}"
        names = [division, *aliases.get(division, ())]
        name_text = "; also known as ".join(names)
        questions[question_id] = Noul(
            instructions=(f"Does this WARNO Steam article explicitly mention the formation "
                          f"{name_text}? Count a mention in the title or article text, including "
                          "a clear abbreviation or alternate spelling. A general reference to "
                          "a country, unit type, or unrelated formation is not a mention."),
        )
        division_ids[question_id] = division
    for index, dlc in enumerate(DLC_TAGS):
        question_id = f"dlc_{index}"
        questions[question_id] = Noul(
            instructions=(f"Does this WARNO Steam article explicitly name or discuss the DLC "
                          f"{dlc}? Mentioning a division that belongs to the DLC does not by itself "
                          "count; that DLC tag is added separately from the division mapping."),
        )
        dlc_ids[question_id] = dlc
    questions["article_type"] = Choice(
        instructions="Which type best describes the main purpose of this WARNO Steam article?",
        criteria={
            "patchlog": "Reports released changes, fixes, balance changes, or patch notes.",
            "roadmap": "Presents future plans, a schedule, or planned content/releases.",
            "other_news": "Any other announcement, preview, event, or general news.",
        },
    )
    return questions, division_ids, dlc_ids


def load_jev_cache(path: Path, question_fingerprint: str) -> dict:
    empty = {"question_fingerprint": question_fingerprint, "responses": {}}
    if not path.exists():
        return empty
    try:
        stored = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"Ignoring unreadable Jev cache {path}: {error}", file=sys.stderr)
        return empty
    if not isinstance(stored, dict):
        print(f"Ignoring invalid Jev cache data in {path}.", file=sys.stderr)
        return empty
    if stored.get("question_fingerprint") != question_fingerprint:
        print("Jev questions changed; discarding the saved response cache.", file=sys.stderr)
        return empty
    if not isinstance(stored.get("responses"), dict):
        print(f"Ignoring invalid Jev cache entries in {path}.", file=sys.stderr)
        return empty
    return stored


def save_jev_cache(path: Path, cache: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_name(path.name + ".tmp")
    temporary_path.write_text(json.dumps(cache, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary_path.replace(path)


def tag_with_jev(items: list[dict], threshold: float, cache_path: Path = CACHE_PATH) -> list[dict]:
    questions, division_ids, dlc_ids = article_questions()
    question_spec = {
        key: question.model_dump(mode="json", exclude_none=True)
        for key, question in questions.items()
    }
    fingerprint_source = json.dumps(
        {"model": JEV_MODEL, "questions": question_spec},
        ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    )
    question_fingerprint = hashlib.sha256(fingerprint_source.encode("utf-8")).hexdigest()
    cache = load_jev_cache(cache_path, question_fingerprint)
    save_jev_cache(cache_path, cache)
    canonical_dlc_map = {
        DIVISION_CANONICAL.get(name, name): dlc for name, dlc in DIVISION_DLC.items()
    }
    tagged = []
    with ExitStack() as stack:
        client = None
        for item in items:
            title = item.get("title", "")
            contents = item.get("contents", "")
            body = plain_text(contents)
            state = {"title": title, "article_text": body}
            state_key = hashlib.sha256(json.dumps(
                state, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")).hexdigest()
            answers = cache["responses"].get(state_key)
            if not isinstance(answers, dict) or set(answers) != set(questions):
                answers = None
            if answers is None:
                if client is None:
                    if not os.environ.get("TYPESAFE_API_KEY"):
                        raise RuntimeError("TYPESAFE_API_KEY is missing and a Jev cache miss needs an API request.")
                    client = stack.enter_context(TypeSafeClient(model=JEV_MODEL))
                response = client.system_one(state=state, questions=questions)
                answers = {
                    key: {"type": "noul", "noul": response.nouls[key].noul}
                    for key in (*division_ids, *dlc_ids)
                }
                type_answer = response.choices["article_type"]
                answers["article_type"] = {
                    "type": "choice", "choice": type_answer.choice,
                    "probabilities": dict(type_answer.probabilities),
                    "confidence": type_answer.confidence,
                }
                cache["responses"][state_key] = answers
                save_jev_cache(cache_path, cache)
                cache_status = "JEV"
            else:
                cache_status = "CACHE"
            print(f"{cache_status} {publication_date(item.get('date', 0))} | {title}", file=sys.stderr)
            division_scores = {division_ids[key]: answers[key]["noul"] for key in division_ids}
            dlc_scores = {dlc_ids[key]: answers[key]["noul"] for key in dlc_ids}
            divisions = sorted((name for name, score in division_scores.items() if score >= threshold), key=str.casefold)
            explicit_dlcs = sorted((name for name, score in dlc_scores.items() if score >= threshold), key=str.casefold)
            dlcs = sorted(set(explicit_dlcs) | {canonical_dlc_map[name] for name in divisions if name in canonical_dlc_map},
                          key=str.casefold)
            division_evidence = {name: {"source": "jev", "yes_probability": score}
                                 for name, score in division_scores.items() if score >= threshold}
            dlc_evidence = {name: {"source": "jev" if name in explicit_dlcs else "division_mapping",
                                   "yes_probability": dlc_scores.get(name)} for name in dlcs}
            for division in divisions:
                print(
                    f"TAG {publication_date(item.get('date', 0))} | {title} | {division} | "
                    f"yes_probability={division_scores[division]:.4f}",
                    file=sys.stderr,
                )
            for dlc in dlcs:
                print(
                    f"TAG {publication_date(item.get('date', 0))} | {title} | {dlc} | "
                    f"yes_probability={dlc_scores.get(dlc, 0.0):.4f}"
                    + (" (inherited from division)" if dlc not in explicit_dlcs else ""),
                    file=sys.stderr,
                )
            type_answer = answers["article_type"]
            post_type = "patchlog" if type_answer["choice"] == "patchlog" else "news"
            print(
                f"TAG {publication_date(item.get('date', 0))} | {title} | {post_type} | "
                f"probability={type_answer['probabilities'][type_answer['choice']]:.4f}",
                file=sys.stderr,
            )
            tagged.append({
                "gid": item.get("gid", ""), "title": title,
                "url": item.get("url", STEAM_HUB),
                "date": publication_date(item.get("date", 0)),
                "type": post_type, "divisions": divisions, "dlc": dlcs,
                "tags": sorted({post_type, *divisions, *dlcs}, key=str.casefold),
                "tag_scores": {"divisions": division_scores, "dlc": dlc_scores,
                               "article_type": type_answer["probabilities"]},
                "tag_evidence": {"divisions": division_evidence, "dlc": dlc_evidence},
                "author": item.get("author", ""), "contents": contents,
            })
    return sorted(tagged, key=lambda post: (post["date"], post["title"]), reverse=True)


def fetch_all(page_size: int) -> list[dict]:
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
                posts.append(post)
        if len(batch) < page_size:
            break
        oldest = min(int(post.get("date", 0)) for post in batch)
        if enddate is not None and oldest >= enddate:
            break
        enddate = oldest
        time.sleep(0.15)
    return sorted(posts, key=lambda post: (int(post.get("date", 0)), post.get("title", "")), reverse=True)


PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>WARNO Devblogs Index</title>
<style>
 :root{color-scheme:dark;--bg:#0a0d12;--panel:#0e1218;--panel-alt:#12161d;--border:rgba(255,255,255,.08);--border-strong:rgba(255,255,255,.16);--text:#e8e8e8;--soft:#c7c5c0;--muted:#a7a5a0;--accent:#c8941e;--accent-hi:#f0c45a}
*{box-sizing:border-box}
body{font:16px/1.5 system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:var(--text);background:radial-gradient(120% 80% at 50% 0%,rgba(40,52,66,.3),transparent 55%),var(--bg);min-height:100vh}
h1{margin-bottom:.2rem;color:var(--accent-hi);letter-spacing:.025em}.muted{color:var(--muted)}.controls{display:grid;gap:.8rem;margin:1.5rem 0}
.search-controls{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(9rem,.6fr);gap:.7rem;align-items:start}
.tag-search-controls{width:min(100%,24rem)}
.tag-controls{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:.7rem;align-items:start}
.selected-tags-controls{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:.8rem;align-items:center}
input,select,button{font:inherit;padding:.55rem .7rem;color:var(--text);background:var(--panel);border:1px solid var(--border-strong);border-radius:4px;accent-color:var(--accent)}
input::placeholder{color:var(--muted)}input:focus,select:focus,button:focus{outline:2px solid var(--accent);outline-offset:1px}button{cursor:pointer}button:hover{border-color:var(--accent);color:var(--accent-hi)}
.search-controls>input,.search-controls>select,.tag-search-controls>input{width:100%;min-width:0}
.tag-group{display:flex;min-width:0;flex-direction:column;gap:.25rem;color:var(--muted);font-size:.85rem}.tag-group select{width:100%;font-size:.9rem}
.selected-tags{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem;color:var(--muted);min-height:2.4rem}
.selected-tags strong{color:var(--soft);font-size:.9rem;margin-right:.2rem}
.selected-tag{border:1px solid rgba(200,148,30,.3);border-radius:3px;background:rgba(200,148,30,.12);padding:.15rem .5rem;color:var(--soft);font-size:.85rem}
.selected-tag>button{margin-left:.3rem;padding:0 .15rem;border:0;background:transparent;color:var(--accent-hi);font-size:1rem;line-height:1;vertical-align:baseline}
.selected-tags-controls>button{white-space:nowrap}
.card{background:var(--panel);border:1px solid var(--border);border-radius:4px;padding:1rem;margin:.75rem 0}.card:hover{border-color:rgba(200,148,30,.45)}.card h2{font-size:1.15rem;margin:0 0 .4rem}
.card h2 a,.summary a{color:var(--accent-hi);text-decoration:none}.card h2 a:hover,.summary a:hover{text-decoration:underline}
.tags{display:flex;flex-wrap:wrap;gap:.35rem;margin-top:.6rem}.tag{background:rgba(200,148,30,.12);border:1px solid rgba(200,148,30,.22);color:var(--soft);border-radius:3px;padding:.1rem .55rem;font-size:.85rem}
.summary img,.summary video{max-width:100%;max-height:180px;height:auto;object-fit:contain;vertical-align:middle}.summary blockquote{margin:.5rem 0;padding-left:.8rem;border-left:3px solid rgba(200,148,30,.55)}
.hidden{display:none}a{color:var(--accent-hi)}
.notice{margin:0 0 .4rem;color:var(--muted);font-size:.75rem;letter-spacing:.08em;text-transform:uppercase}
@media(max-width:800px){.tag-controls{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
@media(max-width:540px){.search-controls,.tag-controls,.selected-tags-controls{grid-template-columns:minmax(0,1fr)}.selected-tags-controls>button{justify-self:start}}
</style>
<h1>WARNO Devblogs Index</h1>
<p class="notice">Unofficial fan-made project; not affiliated with Eugen Systems.</p>
<p class="muted">Generated __GENERATED__. Filter by title, division, article type, or DLC.</p>
<div class="controls">
  <div class="search-controls">
    <input id="q" type="search" placeholder="Search title and tags">
    <select id="type">
      <option value="">All types</option>
      <option>patchlog</option>
      <option>news</option>
    </select>
  </div>
  <div class="tag-search-controls">
    <input id="tagSearch" type="search" placeholder="Find a tag">
  </div>
  <div class="tag-controls">
    <label class="tag-group" for="divisionTags">
      Divisions
      <select id="divisionTags" multiple size="8" aria-label="Select one or more division tags">
__DIVISION_TAGS__
      </select>
    </label>
    <label class="tag-group" for="otherTags">
      Other tags
      <select id="otherTags" multiple size="8" aria-label="Select one or more other tags">
__DLC_TAGS__
      </select>
    </label>
  </div>
  <div class="selected-tags-controls">
    <div id="selectedTags" class="selected-tags" aria-live="polite">
      <strong>Selected tags:</strong><span id="selectedTagList">None</span>
    </div>
    <button id="clearTags" type="button">Clear all selected tags</button>
  </div>
</div>
<p id="count"></p>
<main>
__CARDS__
</main>
<script>
const q = document.getElementById('q');
const type = document.getElementById('type');
const divisionTags = document.getElementById('divisionTags');
const otherTags = document.getElementById('otherTags');
const tagSearch = document.getElementById('tagSearch');
const selectedTagList = document.getElementById('selectedTagList');
const clearTags = document.getElementById('clearTags');
const cards = [...document.querySelectorAll('.card')];
const tagLists = [divisionTags, otherTags];

function filter() {
  let visibleCount = 0;
  const selectedDivisions = [...divisionTags.selectedOptions].map(option => option.value);
  const selectedOtherTags = [...otherTags.selectedOptions].map(option => option.value);
  selectedTagList.replaceChildren();
  const selectedTags = [...selectedDivisions, ...selectedOtherTags];
  if (selectedTags.length) {
    for (const tag of selectedTags) {
      const chip = document.createElement('span');
      chip.className = 'selected-tag';
      const label = document.createElement('span');
      label.textContent = tag;
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.textContent = '×';
      remove.setAttribute('aria-label', 'Remove ' + tag);
      remove.addEventListener('click', () => {
        for (const list of tagLists) {
          for (const option of list.options) {
            if (option.value === tag) option.selected = false;
          }
        }
        filter();
      });
      chip.append(label, remove);
      selectedTagList.append(chip);
    }
  } else {
    selectedTagList.textContent = 'None';
  }
  for (const card of cards) {
    const articleDivisions = card.dataset.divisions ? card.dataset.divisions.split('|') : [];
    const articleOtherTags = card.dataset.dlcs ? card.dataset.dlcs.split('|') : [];
    const matches = (!q.value || card.dataset.search.includes(q.value.toLowerCase()))
      && (!type.value || card.dataset.type === type.value)
      && (!selectedDivisions.length || selectedDivisions.some(tag => articleDivisions.includes(tag)))
      && (!selectedOtherTags.length || selectedOtherTags.some(tag => articleOtherTags.includes(tag)));
    card.classList.toggle('hidden', !matches);
    if (matches) visibleCount++;
  }
  document.getElementById('count').textContent = visibleCount + ' articles';
}

tagSearch.addEventListener('input', () => {
  const search = tagSearch.value.toLowerCase();
  for (const list of tagLists) {
    for (const option of list.options) {
      option.hidden = !option.text.toLowerCase().includes(search);
    }
  }
});

[q, type, ...tagLists].forEach(control => control.addEventListener('input', filter));
clearTags.addEventListener('click', () => {
  for (const list of tagLists) {
    for (const option of list.options) option.selected = false;
  }
  filter();
});
filter();
</script></html>"""


def render(posts: list[dict]) -> str:
    division_tags = sorted({tag for post in posts for tag in post["divisions"]}, key=str.casefold)
    dlc_tags = sorted({tag for post in posts for tag in post["dlc"]}, key=str.casefold)

    def options(values):
        return "\n".join(
            f'        <option value="{html.escape(value, quote=True)}">{html.escape(value)}</option>'
            for value in values
        )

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
    return (PAGE.replace("__GENERATED__", generated)
            .replace("__DIVISION_TAGS__", options(division_tags))
            .replace("__DLC_TAGS__", options(dlc_tags))
            .replace("__CARDS__", "\n".join(cards)))


def main() -> int:
    load_dotenv(Path(__file__).with_name(".env"), override=False)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("docs"))
    parser.add_argument("--count", type=int, default=100, help="posts requested per API page (1-100)")
    parser.add_argument("--test-mode", action="store_true",
                        help="tag the cached Capital Defence article and write test index/JSON")
    parser.add_argument("--tag-threshold", type=float, default=TAG_THRESHOLD,
                        help="minimum Jev yes probability for a division or DLC tag (default: 0.7)")
    args = parser.parse_args()
    if not 1 <= args.count <= 100:
        parser.error("--count must be between 1 and 100")
    if not 0.0 <= args.tag_threshold <= 1.0:
        parser.error("--tag-threshold must be between 0 and 1")
    if args.test_mode:
        archive_path = args.output_dir / "articles.json"
        try:
            archive = json.loads(archive_path.read_text(encoding="utf-8"))
            items = [
                article for article in archive["articles"]
                if article.get("title", "").casefold() == TEST_ARTICLE_TITLE.casefold()
            ][:1]
            if not items:
                raise ValueError(f"article {TEST_ARTICLE_TITLE!r} was not found")
        except (OSError, ValueError, KeyError, TypeError) as error:
            print(f"Cannot build test index from {archive_path}: {error}", file=sys.stderr)
            return 1
    else:
        try:
            items = fetch_all(args.count)
        except (HTTPError, URLError, TimeoutError, ValueError) as error:
            print(f"Steam news fetch failed: {error}", file=sys.stderr)
            return 1
    try:
        posts = tag_with_jev(items, args.tag_threshold)
    except Exception as error:
        print(f"Jev tagging failed: {error}", file=sys.stderr)
        return 1
    args.output_dir.mkdir(parents=True, exist_ok=True)
    index_name = "index-test.html" if args.test_mode else "index.html"
    articles_name = "articles-test.json" if args.test_mode else "articles.json"
    (args.output_dir / index_name).write_text(render(posts), encoding="utf-8")
    data = {"appid": APP_ID, "source": STEAM_HUB,
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "articles": posts}
    (args.output_dir / articles_name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(posts)} articles to {args.output_dir}/{index_name} and {articles_name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
