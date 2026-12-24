"""Fetch and normalize WARNO Steam announcement content."""

import datetime as dt
import html
import json
import re
import time
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

APP_ID = 1611600
API_URL = "https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/"
STEAM_HUB = f"https://store.steampowered.com/news/app/{APP_ID}"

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
