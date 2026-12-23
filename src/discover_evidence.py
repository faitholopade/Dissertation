"""Find sources for manual FRIA review without changing the dissertation corpus."""

import argparse
import csv
import json
import os
import re
from collections import defaultdict
from datetime import UTC, date, datetime
from http.client import HTTPException, HTTPSConnection
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

CORPUS = Path(__file__).resolve().parents[1] / "data/master_annotation_table_v05.csv"

# IDs follow the five scenarios in 08_fria_demo_scenarios.py.
QUERIES = {
    "A": "Public inquiry or audit into automated welfare eligibility, wrongful benefit denials or debt recovery",
    "B": "Regulator findings or court cases about discrimination in automated CV screening and recruitment",
    "C": "Investigation into facial recognition, surveillance and privacy in public housing",
    "D": "Documented errors in AI chatbots or LLM case summaries used to advise on public benefits",
    "E": "Independent audit of discriminatory risk scoring or profiling in employment or public services",
}
FIELDS = ("hits", "title", "url", "published", "corpus_matches", "title_clues",
          "decision", "related_record", "notes")


def search(scenario, key, limit, since):
    """Make one bounded request. Retain metadata only, never headers or page text."""
    request = {"query": QUERIES[scenario], "type": "auto", "numResults": limit}
    if since:
        request["startPublishedDate"] = f"{since.isoformat()}T00:00:00Z"
    connection = HTTPSConnection("api.exa.ai", timeout=30)
    try:
        connection.request("POST", "/search", json.dumps(request), {
            "Content-Type": "application/json", "x-api-key": key,
        })
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError(f"Exa search {scenario} returned HTTP {response.status}")
        body = json.load(response)
    finally:
        connection.close()

    if not isinstance(body, dict) or not isinstance(body.get("results"), list):
        raise ValueError(f"Missing Exa results for {scenario}")
    results = []
    for item in body["results"]:
        if not isinstance(item, dict):
            raise ValueError(f"Malformed Exa result for {scenario}")
        results.append({k: item.get(k) for k in ("title", "url", "publishedDate")})
    return {"scenario": scenario, "request": request, "requestId": body.get("requestId"),
            "retrieved": datetime.now(UTC).isoformat(), "results": results}


def url_key(url):
    """Ignore tracking parameters and fragments for comparison only."""
    parts = urlsplit(url)
    if (parts.scheme not in ("http", "https") or not parts.hostname
            or parts.username is not None or any(c.isspace() for c in url)):
        raise ValueError("Expected an HTTP(S) source URL without credentials")
    params = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
              if not k.lower().startswith("utm_") and k.lower() not in ("fbclid", "gclid")]
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path or "/", urlencode(params), ""))


def long_words(title):
    return set(re.findall(r"[^\W\d_]{8,}", title.casefold()))


def index_corpus(path):
    """Index the existing titles and source links embedded in descriptions."""
    urls, titles, terms = defaultdict(set), defaultdict(set), defaultdict(set)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for record in csv.DictReader(stream):
            ref = record["source_id"] or record["title"]
            label = record["title"].strip()
            if label and label != ref:
                label = f"{ref} — {label}"
            title = " ".join(record["title"].casefold().split())
            if title:
                titles[title].add(ref)
            for word in long_words(title):
                terms[word].add(label or ref)
            for url in re.findall(r"https?://\S+", record["description"]):
                urls[url_key(url)].add(ref)
    return urls, titles, terms


def ranked_results(snapshot):
    """Validate the snapshot format used by live and offline searches."""
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get("searches"), list):
        raise ValueError("Expected a snapshot with a searches list")
    for batch in snapshot["searches"]:
        if (not isinstance(batch, dict) or not isinstance(batch.get("scenario"), str)
                or batch["scenario"] not in QUERIES or not isinstance(batch.get("results"), list)):
            raise ValueError("Expected a scenario A-E and a results list")
        for rank, item in enumerate(batch["results"], 1):
            if not isinstance(item, dict) or not isinstance(item.get("url"), str):
                raise ValueError("Missing source URL")
            for name in ("title", "publishedDate"):
                if item.get(name) is not None and not isinstance(item[name], str):
                    raise ValueError(f"Invalid source {name}")
            yield f"{batch['scenario']}#{rank}", item


def review_rows(snapshot, corpus=CORPUS):
    """Keep distinct sources separate, even when they describe the same case."""
    urls, titles, terms = index_corpus(corpus)
    grouped = {}
    for hit, item in ranked_results(snapshot):
        key = url_key(item["url"])
        title = item.get("title") or ""
        published = item.get("publishedDate") or ""
        row = grouped.setdefault(key, {
            "hits": [], "title": title, "url": item["url"], "published": published,
            "corpus_matches": set(urls.get(key, ())), "title_clues": set(),
        })
        row["hits"].append(hit)
        row["title"] = row["title"] or title
        row["published"] = row["published"] or published
        row["corpus_matches"].update(titles.get(" ".join(title.casefold().split()), ()))
        # Suggest records to inspect. A shared term alone cannot establish identity.
        for word in long_words(title):
            labels = terms.get(word, ())
            if 1 <= len(labels) <= 3:
                row["title_clues"].update(f"{word} ({label})" for label in labels)

    for row in grouped.values():
        row["hits"] = ", ".join(row["hits"])
        if row["corpus_matches"]:
            row["title_clues"].clear()
        for field in ("corpus_matches", "title_clues"):
            row[field] = " | ".join(sorted(row[field]))
        row["decision"] = "pending"
    return list(grouped.values())


def csv_cell(value):
    """Keep externally supplied titles from being interpreted as spreadsheet formulas."""
    text = " ".join(value.split())
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--replay", type=Path, help="Local snapshot, never contacts Exa")
    mode.add_argument("--live", action="store_true", help="Use EXA_API_KEY for one request per scenario")
    parser.add_argument("--scenario", action="append", choices=QUERIES, help="Repeat to select scenarios (default all)")
    parser.add_argument("--since", type=date.fromisoformat, help="Publication date filter (YYYY-MM-DD)")
    parser.add_argument("--limit", type=int, choices=range(1, 11), help="Results per search (default 10)")
    parser.add_argument("--out", type=Path, required=True, help="A new directory for this review")
    args = parser.parse_args(argv)
    if args.replay and (args.scenario or args.since or args.limit):
        parser.error("--scenario, --since and --limit are for live searches only")
    if args.out.exists():
        parser.error("Choose a new --out directory to preserve previous reviews")
    try:
        if args.replay:
            snapshot = json.loads(args.replay.read_text(encoding="utf-8"))
        else:
            key = os.environ.get("EXA_API_KEY", "").strip()
            if not key:
                parser.error("Set EXA_API_KEY or use --replay")
            if not key.isascii() or not key.isprintable():
                parser.error("EXA_API_KEY contains invalid characters")
            scenarios = dict.fromkeys(args.scenario or QUERIES)
            snapshot = {"source": "Exa", "searches": [
                search(s, key, args.limit or 10, args.since) for s in scenarios
            ]}
        rows = review_rows(snapshot)
        args.out.mkdir(parents=True, exist_ok=False)
        with (args.out / "snapshot.json").open("x", encoding="utf-8") as file:
            json.dump(snapshot, file, ensure_ascii=False, indent=2)
            file.write("\n")
        with (args.out / "review.csv").open("x", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            for row in rows:
                writer.writerow({k: csv_cell(v) for k, v in row.items()})
    except (OSError, HTTPException, ValueError, csv.Error) as error:
        parser.error(str(error))
    print(f"{len(rows)} distinct URLs for review in {args.out / 'review.csv'}")


if __name__ == "__main__":
    main()
