"""Build Jev questions, cache responses, and tag articles."""

from contextlib import ExitStack
import hashlib
import json
import os
import sys
from pathlib import Path

from typesafe_sdk import Choice, Noul, TypeSafeClient

from .catalog import (
    DLC_TAGS, DIVISION_CANONICAL, DIVISION_DLC, canonical_divisions, division_aliases,
)
from .steam_content import STEAM_HUB, plain_text, publication_date

TAG_THRESHOLD = 0.85
JEV_MODEL = "jev-latest"
CACHE_PATH = Path(__file__).resolve().parent.parent / ".cache" / "jev-responses.json"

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
