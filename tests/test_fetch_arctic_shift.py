import io
import json
import os
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import fetch_arctic_shift as fas


def fake_opener(pages):
    calls = []

    def opener(req):
        calls.append(req.full_url)
        payload = pages.pop(0) if pages else {"data": []}
        return io.BytesIO(json.dumps(payload).encode())

    opener.calls = calls
    return opener


def post(pid, title, body, days_ago=10, author="u1"):
    ts = datetime.now(tz=timezone.utc).timestamp() - days_ago * 86400
    return {"id": pid, "subreddit": "cats", "author": author,
            "created_utc": ts, "title": title, "selftext": body,
            "score": 5, "num_comments": 3, "permalink": f"/r/cats/{pid}"}


class CollectTest(unittest.TestCase):
    def test_local_filter_and_dedupe(self):
        page = {"data": [
            post("a", "Cat hair everywhere", "pet hair on clothes"),
            post("a", "Cat hair everywhere", "pet hair on clothes"),
            post("b", "Best litter", "no match here"),
            post("c", "Old pet hair post", "pet hair", days_ago=900),
            post("d", "Removed", "[removed]"),
        ]}
        rows = fas.collect(["cats"], ["pet hair"], months=24, pages=1,
                           pause=0, opener=fake_opener([page]))
        self.assertEqual([r["title"] for r in rows], ["Cat hair everywhere"])
        self.assertTrue(rows[0]["url"].startswith("https://www.reddit.com/r/cats/"))

    def test_no_keywords_keeps_all_recent(self):
        page = {"data": [post("a", "One", "x"), post("b", "Two", "y")]}
        rows = fas.collect(["cats"], [], months=24, pages=1,
                           pause=0, opener=fake_opener([page]))
        self.assertEqual(len(rows), 2)


if __name__ == "__main__":
    unittest.main()
