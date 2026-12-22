import argparse
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import parse_qs, parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

from bs4 import BeautifulSoup


SEARCH_URL = (
    "https://wuzzuf.net/a/IT-Software-Development-Jobs-in-Egypt"
    "?filters%5Broles%5D%5B0%5D=IT%2FSoftware%20Development&ref=browse-jobs"
)
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "data" / "jobs.json"
COMPANY_SELECTOR = (
    '[data-testid="company-name"], a.job-company-name, a[href*="/jobs/careers/"], '
    'a[href*="/jobs/c/"], a[href*="/companies/"]'
)


def clean_text(element):
    return " ".join(element.stripped_strings) if element else ""


def job_url(href):
    """Accept only Wuzzuf job detail URLs, dropping tracking parameters."""
    parts = urlsplit(urljoin(SEARCH_URL, href or ""))
    if parts.scheme != "https" or parts.hostname not in {"wuzzuf.net", "www.wuzzuf.net"}:
        return None
    if not parts.path.startswith("/jobs/p/"):
        return None
    return urlunsplit(("https", "wuzzuf.net", parts.path.rstrip("/"), "", ""))


def company_near(element, own_url):
    """Find the company name next to a job title, without borrowing another job's."""
    for parent in list(element.parents)[:6]:
        job_links = {job_url(a.get("href")) for a in parent.select('a[href*="/jobs/p/"]')}
        if job_links - {None, own_url}:
            break  # This block also covers other jobs (e.g. "Similar Jobs").
        # The logo is also a company link but has no text, so check every match.
        for link in parent.select(COMPANY_SELECTOR):
            name = clean_text(link).rstrip(" -")
            if name:
                return name
        # Confidential employers are shown as plain text, without a link.
        if parent.find(string=re.compile(r"^\s*Confidential(?:\s+Company)?\s*-?\s*$", re.I)):
            return "Confidential"
    return ""


def listing_jobs(html):
    """Read titles and company names from links in the search results."""
    soup = BeautifulSoup(html, "html.parser")
    jobs = {}
    for anchor in soup.select('a[href*="/jobs/p/"]'):
        url = job_url(anchor.get("href"))
        title = clean_text(anchor)
        if not url or not title or url in jobs:
            continue
        company = company_near(anchor, url)
        jobs[url] = {"title": title, "company": company, "link": url}
    return list(jobs.values())


def page_url(start):
    parts = urlsplit(SEARCH_URL)
    query = [(key, value) for key, value in parse_qsl(parts.query) if key != "start"]
    if start:
        query.append(("start", str(start)))
    return urlunsplit(parts._replace(query=urlencode(query)))


def next_offset(html, current):
    """Find the next pagination offset while retaining the original filters."""
    soup = BeautifulSoup(html, "html.parser")
    offsets = []
    for anchor in soup.select("a[href]"):
        parts = urlsplit(urljoin(SEARCH_URL, anchor["href"]))
        if parts.hostname not in {"wuzzuf.net", "www.wuzzuf.net"}:
            continue
        if parts.path != urlsplit(SEARCH_URL).path:
            continue
        value = parse_qs(parts.query).get("start", [""])[0]
        if value.isdigit() and int(value) > current:
            offsets.append(int(value))
    return min(offsets) if offsets else None


def results_finished(html):
    text = BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
    match = re.search(r"Showing\s+\d+\s*[-–]\s*(\d+)\s+of\s+(\d+)", text, re.I)
    return bool(match and int(match.group(1)) >= int(match.group(2)))


def detail_value(soup, label):
    for element in soup.select('[data-testid="details-label"]'):
        if clean_text(element).rstrip(":").casefold() == label.casefold():
            value = element.find_next(attrs={"data-testid": "details-text"})
            if value:
                return clean_text(value)
    # Also support pages with ordinary label/value pairs.
    marker = soup.find(string=re.compile(r"^\s*" + re.escape(label) + r"\s*:?\s*$", re.I))
    if marker and marker.parent:
        sibling = marker.parent.find_next_sibling()
        if sibling:
            return clean_text(sibling)
    return ""


def header_fields(soup, heading, company):
    """Read employment badges and location from the job's header."""
    status = work_mode = location = None
    if heading:
        for parent in list(heading.parents)[:6]:
            if parent.name in {"body", "html"}:
                break
            strings = [s.strip() for s in parent.stripped_strings if s.strip()]
            for value in strings:
                normalized = re.sub(r"[\s-]+", "", value).lower()
                if normalized in {"fulltime", "parttime"} and status is None:
                    status = normalized
                if normalized in {"onsite", "hybrid", "remote"} and work_mode is None:
                    work_mode = normalized
            if status and work_mode:
                break
    if company and heading:
        # Locate the company text in the header, then read only its line.
        header = next((p for p in list(heading.parents)[:6]
                       if p.name not in {"body", "html"} and p.select_one(COMPANY_SELECTOR)), None)
        if header:
            for line in header.select(COMPANY_SELECTOR):
                if clean_text(line).casefold() != company.casefold():
                    continue
                for parent in list(line.parents)[:3]:
                    value = clean_text(parent)
                    match = re.fullmatch(re.escape(company) + r"\s*[-–]\s*(.{1,120})", value, re.I)
                    if match:
                        location = match.group(1).strip()
                        break
                if location:
                    break
    return status, location, work_mode


def skill_list(soup):
    marker = soup.find(string=re.compile(r"^\s*Skills\s+and\s+Tools\s*:?\s*$", re.I))
    if not marker:
        return []
    section_title = marker.parent
    for parent in list(marker.parents)[:5]:
        # Stop before the search widens into other sections of the page.
        if any(h is not section_title for h in parent.find_all(re.compile(r"^h[1-6]$"))):
            break
        # Skill chips are leaf elements near the section heading.
        values = []
        for element in parent.find_all(["a", "span", "div", "li"]):
            if element.find(["a", "span", "div", "li"]):
                continue
            value = clean_text(element)
            if not value or re.fullmatch(r"(?:Skills\s+and\s+Tools|See More|See Less):?", value, re.I):
                continue
            if len(value) <= 100 and value not in values:
                values.append(value)
        if values:
            return values
    return []


def parse_detail(html, listing, job_id):
    soup = BeautifulSoup(html, "html.parser")
    experience = detail_value(soup, "Experience Needed")
    education = detail_value(soup, "Education Level")
    if not experience and not education:
        raise RuntimeError("Job details were not found; the page may be unavailable or changed.")
    heading = soup.select_one("h1")
    title = clean_text(heading) or listing["title"]
    company = (company_near(heading, listing["link"]) if heading else "") or listing["company"]
    skills = skill_list(soup)
    status, location, work_mode = header_fields(soup, heading, company)
    return {
        "id": job_id,
        "title": title,
        "company": company,
        "status": status,
        "location": location,
        "work_mode": work_mode,
        "experience_needed": experience or None,
        "education_level": education or None,
        "required_skills": skills,
        "link": listing["link"],
    }


def load_page(page, url):
    response = page.goto(url, wait_until="domcontentloaded", timeout=60000)
    if response is None or response.status >= 400:
        status = response.status if response else "no response"
        raise RuntimeError(f"Could not load {url} (HTTP {status})")


def collect(page, delay, max_pages):
    listings = {}
    offset = 0
    visited = set()
    while True:
        if offset in visited:
            raise RuntimeError("Pagination repeated; stopping to avoid an incomplete catalogue.")
        visited.add(offset)
        load_page(page, page_url(offset))
        page.locator('a[href*="/jobs/p/"]').first.wait_for(timeout=30000)
        html = page.content()
        found = listing_jobs(html)
        if not found:
            raise RuntimeError("No job links found. Wuzzuf may have changed its page layout.")
        new_count = sum(item["link"] not in listings for item in found)
        for item in found:
            listings.setdefault(item["link"], item)
        print(f"Search page {len(visited)}: {len(found)} links, {len(listings)} unique", flush=True)
        if not new_count:
            raise RuntimeError("Search results repeated; pagination could not be confirmed.")
        if max_pages and len(visited) >= max_pages:
            break
        if results_finished(html):
            break
        following = next_offset(html, offset)
        if following is None:
            if len(found) < 20:
                break
            # Wuzzuf commonly displays 20 results per page. Try the next offset
            # if its pagination control did not expose a link.
            following = offset + 20
        offset = following
        time.sleep(delay)

    results = []
    failures = []
    for index, listing in enumerate(listings.values(), 1):
        time.sleep(delay)
        try:
            load_page(page, listing["link"])
            page.locator("h1").first.wait_for(timeout=30000)
            more = page.get_by_text("See More", exact=True)
            if more.count() and more.first.is_visible():
                more.first.click(timeout=5000)
            job = parse_detail(page.content(), listing, index)
            if not job["company"]:
                raise RuntimeError("Company name was not found")
            results.append(job)
            print(f"Job {index}/{len(listings)}: {job['title']}", flush=True)
        except Exception as exc:
            failures.append(listing["link"])
            print(f"Failed {listing['link']}: {exc}", file=sys.stderr, flush=True)
    return results, failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Destination JSON file")
    parser.add_argument("--delay", type=float, default=2.0, help="Seconds between page requests")
    parser.add_argument("--max-pages", type=int, default=0, help="Limit search pages; 0 means all")
    parser.add_argument("--headed", action="store_true", help="Show the Chromium window")
    parser.add_argument("--allow-partial", action="store_true", help="Write successful jobs if some details fail")
    args = parser.parse_args()
    if args.delay < 0 or args.max_pages < 0:
        parser.error("--delay and --max-pages must be nonnegative")
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=not args.headed)
            try:
                page = browser.new_page()
                jobs, failures = collect(page, args.delay, args.max_pages)
            finally:
                browser.close()
        if not jobs or (failures and not args.allow_partial):
            raise RuntimeError("Catalogue not written because one or more jobs could not be read.")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        # Replace only after a complete JSON file has been written.
        temporary = args.output.with_name(args.output.name + ".tmp")
        temporary.write_text(json.dumps(jobs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporary.replace(args.output)
        print(f"Wrote {len(jobs)} jobs to {args.output}")
    except (ImportError, RuntimeError, OSError) as exc:
        print(f"Scraper stopped: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Browser or page error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
