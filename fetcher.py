import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "ReadLaterBoard/0.1 (learning project)"}
TIMEOUT = 8
BLOCKED_CODES = {401, 403, 429}
SUMMARY_LIMIT = 280

def _shorten(text: str) -> str:
    text = " ".join(text.split())
    if len(text) <= SUMMARY_LIMIT:
        return text
    return text[:SUMMARY_LIMIT].rsplit(" ", 1)[0] + "…"

def fetch_page(url: str) -> dict:
    result = {"title": None, "summary": None, "status_code": None, "is_dead": False}
    try:
        resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)
    except requests.RequestException:
        result["is_dead"] = True  # DNS failure, timeout, refused connection
        return result

    result["status_code"] = resp.status_code
    result["is_dead"] = resp.status_code >= 400 and resp.status_code not in BLOCKED_CODES
    if result["is_dead"] or "text/html" not in resp.headers.get("Content-Type", ""):
        return result

    soup = BeautifulSoup(resp.text, "html.parser")
    if soup.title and soup.title.string:
        result["title"] = soup.title.string.strip()

    desc = None
    for attrs in ({"name": "description"}, {"property": "og:description"}):
        tag = soup.find("meta", attrs=attrs)
        if tag and tag.get("content"):
            desc = tag["content"]
            break
    if not desc:
        for p in soup.find_all("p"):
            text = p.get_text(" ", strip=True)
            if len(text) > 80:
                desc = text
                break

    result["summary"] = _shorten(desc) if desc else None
    return result