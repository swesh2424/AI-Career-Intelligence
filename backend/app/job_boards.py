"""Fetch public job postings from Greenhouse, Lever and Ashby (no API keys needed)."""
import asyncio
import html
import re

import httpx

# Company boards searched when a request doesn't name any.
# The slug is the company part of its careers URL.
DEFAULT_BOARDS = {
    "greenhouse": ["stripe", "airbnb"],
    "lever": ["palantir"],
    "ashby": ["ramp"],
}

SLUG_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def _strip_html(value: str) -> str:
    # Greenhouse sends HTML with escaped tags, so unescape before and after stripping.
    text = re.sub(r"<[^>]+>", " ", html.unescape(value or ""))
    return " ".join(html.unescape(text).split())


def _job(source, company, job_id, title, location, url, description):
    return {
        "id": f"{source}:{company}:{job_id}",
        "source": source,
        "company": company,
        "title": title or "",
        "location": location or "",
        "url": url or "",
        "description": description,
    }


async def fetch_greenhouse(client: httpx.AsyncClient, company: str) -> list[dict]:
    response = await client.get(
        f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs",
        params={"content": "true"},
    )
    response.raise_for_status()

    return [
        _job(
            "greenhouse", company, item["id"], item.get("title"),
            (item.get("location") or {}).get("name"),
            item.get("absolute_url"),
            _strip_html(item.get("content", "")),
        )
        for item in response.json().get("jobs", [])
    ]


async def fetch_lever(client: httpx.AsyncClient, company: str) -> list[dict]:
    params = {"mode": "json"}
    response = await client.get(
        f"https://api.lever.co/v0/postings/{company}", params=params
    )

    # Some companies are hosted on Lever's EU instance.
    if response.status_code == 404:
        response = await client.get(
            f"https://api.eu.lever.co/v0/postings/{company}", params=params
        )
    response.raise_for_status()

    jobs = []
    for item in response.json():
        # Requirements usually live in "lists", not in the main description.
        sections = [item.get("descriptionPlain", "")]
        sections += [
            f"{block.get('text', '')} {_strip_html(block.get('content', ''))}"
            for block in item.get("lists", [])
        ]
        sections.append(item.get("additionalPlain", ""))

        jobs.append(_job(
            "lever", company, item["id"], item.get("text"),
            (item.get("categories") or {}).get("location"),
            item.get("hostedUrl"),
            " ".join(filter(None, sections)),
        ))
    return jobs


async def fetch_ashby(client: httpx.AsyncClient, company: str) -> list[dict]:
    response = await client.get(
        f"https://api.ashbyhq.com/posting-api/job-board/{company}"
    )
    response.raise_for_status()

    return [
        _job(
            "ashby", company, item.get("id") or item.get("jobUrl"),
            item.get("title"), item.get("location"), item.get("jobUrl"),
            item.get("descriptionPlain")
            or _strip_html(item.get("descriptionHtml", "")),
        )
        for item in response.json().get("jobs", [])
        if item.get("isListed", True)
    ]


FETCHERS = {
    "greenhouse": fetch_greenhouse,
    "lever": fetch_lever,
    "ashby": fetch_ashby,
}


async def fetch_all_jobs(boards: dict[str, list[str]]) -> tuple[list[dict], list[str]]:
    """Fetch every board concurrently. One failing board doesn't stop the rest."""
    jobs, errors, targets = [], [], []

    for source, companies in boards.items():
        for company in companies:
            company = company.strip()
            # Slugs go into the URL path, so reject anything unexpected.
            if SLUG_PATTERN.fullmatch(company):
                targets.append((source, company))
            elif company:
                errors.append(f"{source}: invalid company name '{company}'")

    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        results = await asyncio.gather(
            *(FETCHERS[source](client, company) for source, company in targets),
            return_exceptions=True,
        )

    for (source, company), result in zip(targets, results):
        if isinstance(result, Exception):
            print(f"JOB BOARD ERROR ({source}/{company}):", repr(result))
            errors.append(f"{source}: could not fetch '{company}'")
        else:
            jobs.extend(result)

    return jobs, errors


def rank_jobs(jobs, resume_skills, extract_skills, limit=50) -> list[dict]:
    """Score each job by the share of its skills found in the resume."""
    have = {skill.strip().lower() for skill in resume_skills}
    ranked = []

    for job in jobs:
        job_skills = extract_skills(f"{job['title']} {job['description']}")
        matched = [s for s in job_skills if s.lower() in have]
        if not matched:
            continue

        ranked.append({
            **{k: v for k, v in job.items() if k != "description"},
            "matched_skills": matched,
            "missing_skills": [s for s in job_skills if s.lower() not in have],
            "match_score": round(100 * len(matched) / len(job_skills)),
        })

    ranked.sort(key=lambda j: (j["match_score"], len(j["matched_skills"])), reverse=True)
    return ranked[:limit]
