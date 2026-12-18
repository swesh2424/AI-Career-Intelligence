import html
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import requests

from backend.app.matching import match_skills
from backend.app.skill_extractor import extract_skills


# --------------------------------------------------
# JOB BOARD CONFIGURATION
# --------------------------------------------------

GREENHOUSE_COMPANIES = ["stripe", "airbnb"]
LEVER_COMPANIES = ["palantir"]
ASHBY_COMPANIES = ["ramp"]

MAX_PER_SOURCE = 50


# --------------------------------------------------
# LOCATION CONFIGURATION
# --------------------------------------------------

OPEN_TO_US = re.compile(
    r"\b(us|usa|u\.s\.|united states|north america|americas|"
    r"worldwide|anywhere|global|kentucky|ky)\b",
    re.IGNORECASE,
)


def strip_html(value):
    """Convert HTML into readable text."""

    text = re.sub(r"<[^>]+>", " ", html.unescape(value or ""))

    return " ".join(text.split())


def get_json(url, params=None):
    """Make an API request and return JSON."""

    response = requests.get(
        url,
        params=params,
        timeout=30,
        headers={
            "User-Agent": "AI-Job-Intelligence/1.0"
        }
    )

    response.raise_for_status()

    return response.json()


# --------------------------------------------------
# GREENHOUSE API
# --------------------------------------------------

def search_greenhouse_jobs(company):

    data = get_json(
        f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs",
        {"content": "true"}
    )

    jobs = []

    for job in data.get("jobs", []):

        location = (job.get("location") or {}).get("name", "")

        jobs.append({
            "title": job.get("title"),
            "company": company.title(),
            "location": location,
            "places": [location],
            "remote": "remote" in location.lower(),
            "description": strip_html(job.get("content")),
            "url": job.get("absolute_url"),
            "salary": None,
            "source": "Greenhouse"
        })

    return jobs


# --------------------------------------------------
# LEVER API
# --------------------------------------------------

def search_lever_jobs(company):

    data = get_json(
        f"https://api.lever.co/v0/postings/{company}",
        {"mode": "json"}
    )

    jobs = []

    for job in data:

        categories = job.get("categories") or {}

        locations = categories.get("allLocations") or []

        if isinstance(locations, str):
            locations = [locations]

        if not locations and categories.get("location"):
            locations = [categories.get("location")]

        if job.get("country"):
            locations.append(job.get("country"))

        parts = [
            job.get("descriptionPlain", ""),
            job.get("additionalPlain", "")
        ]

        parts += [
            strip_html(block.get("content"))
            for block in job.get("lists", [])
        ]

        workplace = job.get("workplaceType", "")

        jobs.append({
            "title": job.get("text"),
            "company": company.title(),
            "location": categories.get("location"),
            "places": locations,
            "remote": workplace.lower() == "remote",
            "description": " ".join(filter(None, parts)),
            "url": job.get("hostedUrl"),
            "salary": None,
            "source": "Lever"
        })

    return jobs


# --------------------------------------------------
# ASHBY API
# --------------------------------------------------

def search_ashby_jobs(company):

    data = get_json(
        f"https://api.ashbyhq.com/posting-api/job-board/{company}"
    )

    jobs = []

    for job in data.get("jobs", []):

        if not job.get("isListed", True):
            continue

        places = []

        if job.get("location"):
            places.append(job.get("location"))

        for place in job.get("secondaryLocations") or []:
            places.append(place.get("location", ""))

        country = (
            (job.get("address") or {})
            .get("postalAddress", {})
            .get("addressCountry")
        )

        if country:
            places.append(country)

        workplace = job.get("workplaceType", "")

        is_remote = (
            workplace.lower() == "remote"
            or (
                bool(job.get("isRemote"))
                and workplace.lower() != "hybrid"
            )
        )

        jobs.append({
            "title": job.get("title"),
            "company": company.title(),
            "location": job.get("location"),
            "places": places,
            "remote": is_remote,
            "description": (
                job.get("descriptionPlain")
                or strip_html(job.get("descriptionHtml"))
            ),
            "url": job.get("jobUrl"),
            "salary": None,
            "source": "Ashby"
        })

    return jobs


# --------------------------------------------------
# REMOTIVE API
# --------------------------------------------------

def search_remotive_jobs(search_term="software engineer"):

    url = "https://remotive.com/api/remote-jobs"

    params = {
        "search": search_term,
        "limit": 20
    }

    data = get_json(url, params)

    jobs = []

    for job in data.get("jobs", []):

        jobs.append({
            "title": job.get("title"),
            "company": job.get("company_name"),
            "location": job.get("candidate_required_location"),
            "places": [job.get("candidate_required_location", "")],
            "remote": True,
            "description": job.get("description", ""),
            "url": job.get("url"),
            "salary": job.get("salary"),
            "source": "Remotive"
        })

    return jobs


# --------------------------------------------------
# HIMALAYAS API
# --------------------------------------------------

def search_himalayas_jobs(search_term="software engineer"):

    url = "https://himalayas.app/jobs/api"

    data = get_json(url)

    jobs = []

    if isinstance(data, dict):
        job_list = data.get("jobs", [])
    else:
        job_list = data

    for job in job_list:

        title = job.get("title", "")

        description = job.get("description", "")

        if (
            search_term.lower() not in title.lower()
            and search_term.lower() not in description.lower()
        ):
            continue

        restrictions = job.get("locationRestrictions") or []

        location = (
            job.get("location")
            or ", ".join(str(p) for p in restrictions)
        )

        jobs.append({
            "title": title,
            "company": (
                job.get("companyName")
                or job.get("company_name")
            ),
            "location": location,
            "places": [location] + restrictions,
            "remote": True,
            "description": description,
            "url": (
                job.get("applicationLink")
                or job.get("url")
            ),
            "salary": job.get("salary"),
            "source": "Himalayas"
        })

    return jobs


# --------------------------------------------------
# LOCATION AND REMOTE FILTERING
# --------------------------------------------------

def is_remote_job(job):

    if job.get("remote"):
        return True

    location = " ".join(
        str(place)
        for place in job.get("places", [])
        if place
    )

    location += " " + str(job.get("location") or "")

    return bool(
        re.search(
            r"\b(remote|work from home|distributed)\b",
            location,
            re.IGNORECASE
        )
    )


def matches_location(job, location):

    if not location:
        return True

    places = " ".join(
        str(place)
        for place in job.get("places", [])
        if place
    )

    places += " " + str(job.get("location") or "")

    if location.lower() == "united states":

        return (
            is_remote_job(job)
            and (
                not places.strip()
                or bool(OPEN_TO_US.search(places))
            )
            or bool(
                re.search(
                    r"\b(united states|usa|u\.s\.|us)\b",
                    places,
                    re.IGNORECASE
                )
            )
        )

    city = location.split(",")[0].strip()

    state = (
        location.split(",")[1].strip()
        if "," in location
        else ""
    )

    city_match = bool(
        re.search(
            rf"\b{re.escape(city)}\b",
            places,
            re.IGNORECASE
        )
    )

    state_match = (
        not state
        or bool(
            re.search(
                rf"\b{re.escape(state)}\b",
                places,
                re.IGNORECASE
            )
        )
    )

    # Local jobs or remote jobs open to US applicants.
    if city_match and state_match:
        return True

    if is_remote_job(job):

        return (
            not places.strip()
            or bool(OPEN_TO_US.search(places))
        )

    return False


def filter_jobs_by_location(jobs, location, remote):

    filtered_jobs = []

    for job in jobs:

        remote_job = is_remote_job(job)

        # Remote only
        if remote == "only" and not remote_job:
            continue

        # On-site only
        if remote == "exclude" and remote_job:
            continue

        # Apply selected location
        if not matches_location(job, location):
            continue

        filtered_jobs.append(job)

    return filtered_jobs


# --------------------------------------------------
# SEARCH ALL JOB SOURCES
# --------------------------------------------------

def search_jobs(location="United States"):

    searches = [
        ("Remotive", search_remotive_jobs, ()),
        ("Himalayas", search_himalayas_jobs, ())
    ]

    searches += [
        (
            f"Greenhouse/{company}",
            search_greenhouse_jobs,
            (company,)
        )
        for company in GREENHOUSE_COMPANIES
    ]

    searches += [
        (
            f"Lever/{company}",
            search_lever_jobs,
            (company,)
        )
        for company in LEVER_COMPANIES
    ]

    searches += [
        (
            f"Ashby/{company}",
            search_ashby_jobs,
            (company,)
        )
        for company in ASHBY_COMPANIES
    ]

    all_jobs = []

    with ThreadPoolExecutor(max_workers=8) as pool:

        futures = [
            (
                name,
                pool.submit(func, *args)
            )
            for name, func, args in searches
        ]

        for name, future in futures:

            try:

                jobs = future.result()

                print(
                    f"{name}: fetched {len(jobs)} jobs"
                )

                all_jobs.extend(jobs)

            except Exception as error:

                print(
                    f"{name} API error: {error}"
                )

    print(
        f"Total jobs fetched before filtering: {len(all_jobs)}"
    )

    # Remove duplicate jobs
    unique_jobs = []

    seen_jobs = set()

    for job in all_jobs:

        key = (
            (job.get("company") or "").lower(),
            (job.get("title") or "").lower()
        )

        if key not in seen_jobs:

            seen_jobs.add(key)

            unique_jobs.append(job)

    return unique_jobs


# --------------------------------------------------
# MATCH JOBS AGAINST RESUME
# --------------------------------------------------

def filter_jobs_by_match(
    jobs,
    resume_skills,
    threshold=1
):

    matching_jobs = []

    for job in jobs:

        description = job.get("description", "")

        job_skills = extract_skills(description)

        if not job_skills:
            continue

        match_result = match_skills(
            resume_skills,
            job_skills
        )

        if match_result["match_score"] >= threshold:

            job["match_score"] = match_result["match_score"]

            job["matching_skills"] = (
                match_result["matching_skills"]
            )

            job["missing_skills"] = (
                match_result["missing_skills"]
            )

            matching_jobs.append(job)

    return matching_jobs


# --------------------------------------------------
# MAIN SEARCH FUNCTION
# --------------------------------------------------

def search_matching_jobs(
    resume_skills,
    location="Lexington, KY",
    remote="include"
):

    print("\nStarting job search...")

    print("Selected location:", location)

    print("Remote preference:", remote)

    print("Resume skills:", resume_skills)

    # Retrieve jobs
    jobs = search_jobs(location)

    print(
        f"Jobs retrieved: {len(jobs)}"
    )

    # Apply location and remote filters
    filtered_jobs = filter_jobs_by_location(
        jobs,
        location,
        remote
    )

    print(
        f"Jobs after location filtering: {len(filtered_jobs)}"
    )

    # Match jobs against resume
    matching_jobs = filter_jobs_by_match(
        filtered_jobs,
        resume_skills,
        threshold=1
    )

    print(
        f"Jobs matching resume: {len(matching_jobs)}"
    )

    # Sort by highest match score
    matching_jobs.sort(
        key=lambda job: (
            job["match_score"],
            len(job["matching_skills"])
        ),
        reverse=True
    )

    # Limit results per source
    counts = Counter()

    results = []

    for job in matching_jobs:

        if counts[job["source"]] < MAX_PER_SOURCE:

            counts[job["source"]] += 1

            results.append(job)

    print(
        "RESULTS BY SOURCE:",
        dict(counts)
    )

    print(
        "TOTAL MATCHING JOBS:",
        len(results)
    )

    return results