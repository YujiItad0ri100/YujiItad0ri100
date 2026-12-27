import json
from datetime import datetime, timezone
from pathlib import Path

import requests

TIMEOUT = 30
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; Sayan-CP-Dashboard/2.0)"}
OUT = Path("docs/data/stats.json")


def get(url, **kwargs):
    response = requests.get(url, headers=HEADERS, timeout=TIMEOUT, **kwargs)
    response.raise_for_status()
    return response


def get_json(url, **kwargs):
    return get(url, **kwargs).json()


def codeforces():
    handle = "sayansamantabirth2005"
    item = {"name": "Codeforces", "handle": handle,
            "url": f"https://codeforces.com/profile/{handle}"}
    try:
        info = get_json("https://codeforces.com/api/user.info",
                        params={"handles": handle})["result"][0]
        item.update(rating=info.get("rating"), rank=info.get("rank"),
                    max_rating=info.get("maxRating"))
        solved = set()
        start = 1
        while True:
            batch = get_json("https://codeforces.com/api/user.status",
                             params={"handle": handle, "from": start, "count": 1000})["result"]
            for sub in batch:
                if sub.get("verdict") == "OK":
                    problem = sub.get("problem", {})
                    key = (problem.get("contestId"), problem.get("index"))
                    if None not in key:
                        solved.add(key)
            if len(batch) < 1000:
                break
            start += len(batch)
        item["solved"] = len(solved)
        item["last_success_at"] = datetime.now(timezone.utc).isoformat()
    except Exception as exc:
        item["error"] = f"{type(exc).__name__}: {str(exc)[:240]}"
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
        response = requests.post(
            "https://leetcode.com/graphql",
            headers={**HEADERS, "Content-Type": "application/json", "Referer": item["url"]},
            json={"query": query, "variables": {"username": handle}},
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()
        if data.get("errors"):
            raise ValueError(str(data["errors"])[:200])
        user = data.get("data", {}).get("matchedUser")
        if not user:
            raise ValueError("Profile not found or LeetCode did not return matchedUser")
        counts = {row["difficulty"]: row["count"]
                  for row in user["submitStatsGlobal"]["acSubmissionNum"]}
        item.update(solved=counts.get("All"), easy=counts.get("Easy"),
                    medium=counts.get("Medium"), hard=counts.get("Hard"),
                    ranking=user.get("profile", {}).get("ranking"))
        item["last_success_at"] = datetime.now(timezone.utc).isoformat()
    except Exception as exc:
        item["error"] = f"{type(exc).__name__}: {str(exc)[:240]}"
    return item


def codechef():
    handle = "sayan1e9plus7"
    item = {"name": "CodeChef", "handle": handle,
            "url": f"https://www.codechef.com/users/{handle}"}
    try:
        response = get(item["url"])
        html = response.text
        patterns = [
            r"Total\\s+Problems\\s+Solved\\s*</[^>]+>\\s*<[^>]*>\\s*([\\d,]+)",
            r"Total Problems Solved[^0-9]{0,160}([\\d,]+)",
            r"Fully\\s+Solved[^0-9]{0,120}([\\d,]+)",
        ]
        for pattern in patterns:
            match = __import__("re").search(pattern, html, __import__("re").I | __import__("re").S)
            if match:
                item["solved"] = int(match.group(1).replace(",", ""))
                break
        rating = __import__("re").search(r"""class=["']rating-number["'][^>]*>\\s*(\\d+)""", html, __import__("re").I)
        stars = __import__("re").search(r"(\\d)★", html)
        if rating:
            item["rating"] = int(rating.group(1))
        if stars:
            item["rank"] = stars.group(1) + " star"
        if "solved" not in item and "rating" not in item:
            raise ValueError(f"Profile HTML loaded but expected stats were not found (HTTP {response.status_code})")
        item["last_success_at"] = datetime.now(timezone.utc).isoformat()
    except Exception as exc:
        item["error"] = f"{type(exc).__name__}: {str(exc)[:240]}"
    return item


def codolio():
    return {"name": "Codolio", "handle": "SayanCoder1e9_05",
            "url": "https://codolio.com/profile/SayanCoder1e9_05",
            "solved": None, "rating": None,
            "note": "Aggregate profile; excluded from totals to avoid cross-platform double counting."}


def main():
    platforms = [codeforces(), leetcode(), codechef(), codolio()]
    successful = sum("error" not in p and p["name"] != "Codolio" for p in platforms)
    payload = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "successful_platforms": successful,
        "platforms": platforms,
        "total_note": "Sum of individual platform totals; duplicates across sites may exist.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    if successful == 0:
        raise SystemExit("All statistics providers failed; see per-platform errors above.")


if __name__ == "__main__":
    main()
