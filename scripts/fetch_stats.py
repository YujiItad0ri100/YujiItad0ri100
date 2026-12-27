import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests

TIMEOUT = 35
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; Sayan-CP-Dashboard/1.0)"}
OUT = Path("docs/data/stats.json")


def request(url, **kwargs):
    response = requests.get(url, headers=HEADERS, timeout=TIMEOUT, **kwargs)
    response.raise_for_status()
    return response


def get_json(url, **kwargs):
    return request(url, **kwargs).json()


def codeforces():
    handle = "sayansamantabirth2005"
    item = {"name": "Codeforces", "handle": handle,
            "url": f"https://codeforces.com/profile/{handle}"}
    try:
        info = get_json("https://codeforces.com/api/user.info",
                        params={"handles": handle})["result"][0]
        item.update(rating=info.get("rating"), rank=info.get("rank"),
                    max_rating=info.get("maxRating"))
        # Use the user's profile submission list; Codeforces caps one request at 1000 items.
        solved = set()
        start = 1
        while True:
            batch = get_json("https://codeforces.com/api/user.status",
                             params={"handle": handle, "from": start, "count": 1000})["result"]
            for submission in batch:
                if submission.get("verdict") == "OK":
                    problem = submission.get("problem", {})
                    key = (problem.get("contestId"), problem.get("index"))
                    if key[0] is not None and key[1] is not None:
                        solved.add(key)
            if len(batch) < 1000:
                break
            start += len(batch)
        item["solved"] = len(solved)
    except Exception as exc:
        item["error"] = f"{type(exc).__name__}: {str(exc)[:220]}"
    return item


def leetcode():
    handle = "YutaOkk0tsu"
    item = {"name": "LeetCode", "handle": handle,
            "url": f"https://leetcode.com/u/{handle}/"}
    query = """query userProblemsSolved($username: String!) {
      matchedUser(username: $username) {
        submitStatsGlobal { acSubmissionNum { difficulty count } }
        profile { ranking }
      }
    }"""
    try:
        data = get_json("https://leetcode.com/graphql",
                        params={"query": query, "variables": json.dumps({"username": handle})})
        user = data.get("data", {}).get("matchedUser")
        if not user:
            raise ValueError("Profile not found or endpoint did not return matchedUser")
        counts = {row["difficulty"]: row["count"]
                  for row in user["submitStatsGlobal"]["acSubmissionNum"]}
        item.update(solved=counts.get("All"), easy=counts.get("Easy"),
                    medium=counts.get("Medium"), hard=counts.get("Hard"),
                    ranking=user.get("profile", {}).get("ranking"))
    except Exception as exc:
        item["error"] = f"{type(exc).__name__}: {str(exc)[:220]}"
    return item


def codechef():
    handle = "sayan1e9plus7"
    item = {"name": "CodeChef", "handle": handle,
            "url": f"https://www.codechef.com/users/{handle}"}
    try:
        response = request(item["url"])
        html = response.text
        # Support markup variants currently used in public CodeChef profile pages.
        patterns = [
            r"Total\s+Problems\s+Solved\s*</[^>]+>\s*<[^>]*>\s*([\d,]+)",
            r"Total Problems Solved[^0-9]{0,160}([\d,]+)",
            r"Fully\s+Solved[^0-9]{0,120}([\d,]+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, html, re.I | re.S)
            if match:
                item["solved"] = int(match.group(1).replace(",", ""))
                break
        rating = re.search(r'class=["\\']rating-number["\\'][^>]*>\s*(\d+)', html, re.I)
        stars = re.search(r"(\d)★", html)
        if rating:
            item["rating"] = int(rating.group(1))
        if stars:
            item["rank"] = stars.group(1) + " star"
        if "solved" not in item and "rating" not in item:
            raise ValueError(f"Profile HTML returned but fields were not found (HTTP {response.status_code})")
    except Exception as exc:
        item["error"] = f"{type(exc).__name__}: {str(exc)[:220]}"
    return item


def codolio():
    return {"name": "Codolio", "handle": "SayanCoder1e9_05",
            "url": "https://codolio.com/profile/SayanCoder1e9_05",
            "solved": None, "rating": None,
            "note": "Aggregate profile; excluded from platform totals to avoid double counting."}


def main():
    platforms = [codeforces(), leetcode(), codechef(), codolio()]
    payload = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "platforms": platforms,
        "total_note": "Sum of reported individual platform counts; cross-platform duplicates may exist.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
