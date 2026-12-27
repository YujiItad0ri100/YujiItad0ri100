import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests

TIMEOUT = 25
HEADERS = {"User-Agent": "Sayan-CP-Dashboard/1.0 (public profile statistics)"}
OUT = Path("docs/data/stats.json")


def get_json(url, **kwargs):
    response = requests.get(url, headers=HEADERS, timeout=TIMEOUT, **kwargs)
    response.raise_for_status()
    return response.json()


def codeforces():
    handle = "sayansamantabirth2005"
    item = {"name": "Codeforces", "handle": handle,
            "url": f"https://codeforces.com/profile/{handle}"}
    try:
        info = get_json("https://codeforces.com/api/user.info", params={"handles": handle})["result"][0]
        submissions = get_json("https://codeforces.com/api/user.status",
                               params={"handle": handle, "from": 1, "count": 100000})["result"]
        solved = {(s["problem"].get("contestId"), s["problem"].get("index"))
                  for s in submissions if s.get("verdict") == "OK"}
        item.update(solved=len(solved), rating=info.get("rating"),
                    rank=info.get("rank"), max_rating=info.get("maxRating"))
    except Exception as exc:
        item["error"] = str(exc)[:180]
    return item


def leetcode():
    handle = "YutaOkk0tsu"
    item = {"name": "LeetCode", "handle": handle,
            "url": f"https://leetcode.com/u/{handle}/"}
    query = """query userProblemsSolved($username: String!) {
      allQuestionsCount { difficulty count }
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
            raise ValueError("LeetCode profile not found or public data unavailable")
        counts = {x["difficulty"]: x["count"]
                  for x in user["submitStatsGlobal"]["acSubmissionNum"]}
        item.update(solved=counts.get("All"), easy=counts.get("Easy"),
                    medium=counts.get("Medium"), hard=counts.get("Hard"),
                    rating=None, rank=str(user.get("profile", {}).get("ranking") or "") or None)
    except Exception as exc:
        item["error"] = str(exc)[:180]
    return item


def codechef():
    handle = "sayan1e9plus7"
    item = {"name": "CodeChef", "handle": handle,
            "url": f"https://www.codechef.com/users/{handle}"}
    try:
        html = requests.get(item["url"], headers=HEADERS, timeout=TIMEOUT).text
        # CodeChef has no stable public JSON profile API; parse the public profile label.
        match = re.search(r"Total\\s+Problems\\s+Solved\\s*</[^>]+>\\s*<[^>]*>\\s*([\\d,]+)", html, re.I)
        if not match:
            match = re.search(r"Total Problems Solved[^0-9]{0,160}([\\d,]+)", html, re.I | re.S)
        rating = re.search(r'class="rating-number"[^>]*>\\s*(\\d+)', html, re.I)
        stars = re.search(r"(\\d)★", html)
        if match:
            item["solved"] = int(match.group(1).replace(",", ""))
        if rating:
            item["rating"] = int(rating.group(1))
        if stars:
            item["rank"] = stars.group(1) + " star"
        if "solved" not in item and "rating" not in item:
            raise ValueError("CodeChef profile markup did not expose expected fields")
    except Exception as exc:
        item["error"] = str(exc)[:180]
    return item


def codolio():
    # Codolio is shown as an additional portfolio/aggregate link, not added to the total:
    # its cross-platform totals overlap the individual accounts and would double-count.
    return {"name": "Codolio", "handle": "SayanCoder1e9_05",
            "url": "https://codolio.com/profile/SayanCoder1e9_05",
            "solved": None, "rating": None,
            "note": "Cross-platform aggregate; excluded from total to avoid double counting."}


def main():
    platforms = [codeforces(), leetcode(), codechef(), codolio()]
    payload = {"updated_at": datetime.now(timezone.utc).isoformat(),
               "platforms": platforms,
               "total_note": "Sum of reported individual platform counts; cross-platform duplicates may exist."}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
