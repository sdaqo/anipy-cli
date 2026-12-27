"""Optional AAR catalog discovery. Requests run only after explicit user action."""

from dataclasses import dataclass
import time
from typing import Any, Dict, List, Optional
from urllib.parse import quote

import requests


class AarError(Exception):
    pass


@dataclass(frozen=True)
class AarResult:
    work_id: str
    title: str
    year: Optional[int]


class AarClient:
    def __init__(self, api_key: str, session: Optional[requests.Session] = None):
        self.last_request_at = 0.0
        self.api_key = api_key.strip()
        self.session = session if session is not None else requests.Session()

    def _request(
        self, path: str, body: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        if not self.api_key:
            raise AarError(
                "Set AAR_API_KEY to your own API key. Register for a free key at "
                "https://aarecords.tech/signup (daily quotas apply)."
            )
        delay = max(0.0, 1.05 - (time.monotonic() - self.last_request_at))
        if delay:
            time.sleep(delay)
        try:
            response = self.session.request(
                "POST" if body is not None else "GET",
                "https://api.aarecords.tech/v2" + path,
                headers={"x-api-key": self.api_key, "Accept": "application/json"},
                json=body,
                timeout=(5, 30),
                allow_redirects=False,
            )
            if response.status_code in (401, 403):
                raise AarError("AAR rejected the API key. Check your AAR dashboard.")
            if response.status_code in (402, 429):
                raise AarError(
                    "AAR quota or rate limit reached. Check your plan or try later."
                )
            if not 200 <= response.status_code < 300:
                raise AarError(f"AAR is unavailable (HTTP {response.status_code}).")
            data = response.json()
        except requests.Timeout:
            raise AarError("AAR timed out. Please try again.") from None
        except requests.RequestException:
            raise AarError("Could not connect to AAR.") from None
        except ValueError:
            raise AarError("AAR returned an invalid response.") from None
        finally:
            self.last_request_at = time.monotonic()
        if not isinstance(data, dict):
            raise AarError("AAR returned an invalid response.")
        return data

    def _results(self, rows: Any) -> List[AarResult]:
        if not isinstance(rows, list):
            raise AarError("AAR returned an invalid result list.")
        results = []
        seen = set()
        for row in rows:
            if not isinstance(row, dict) or row.get("type") != "anime":
                continue
            work_id = row.get("work_id")
            title = row.get("title")
            if (
                not isinstance(work_id, str)
                or not work_id
                or not isinstance(title, str)
                or not title.strip()
                or work_id in seen
            ):
                continue
            seen.add(work_id)
            # Do not pass terminal control sequences from remote titles to the UI.
            title = "".join(ch for ch in title if ch.isprintable()).strip()
            if not title:
                continue
            year = row.get("release_year")
            results.append(
                AarResult(work_id, title, year if type(year) is int else None)
            )
        return results

    def search(self, query: str) -> List[AarResult]:
        question = query.strip()
        if not 1 <= len(question) <= 2000:
            raise AarError("Enter a description between 1 and 2,000 characters.")
        data = self._request(
            "/search",
            {
                "question": question,
                "catalog": "all_sfw",
                "mode": "hybrid",
                "limit": 12,
                "include_text": False,
                "scope": {"types": ["anime"], "adult": False},
            },
        )
        return self._results(data.get("results"))

    def recommend(self, seeds: List[str]) -> List[AarResult]:
        if not 1 <= len(seeds) <= 5:
            raise AarError("Provide between one and five anime titles or IDs.")
        ids = []
        for seed_number, seed in enumerate(seeds, 1):
            value = seed.strip()
            if not 1 <= len(value) <= 300:
                raise AarError("Each recommendation seed must be 1 to 300 characters.")
            data = self._request("/resolve?name=" + quote(value, safe=""))
            work_id = data.get("resolved_work_id")
            matches = data.get("matches")
            if not isinstance(work_id, str) or not isinstance(matches, list):
                raise AarError(
                    f"AAR could not resolve recommendation seed {seed_number}."
                )
            if not any(
                isinstance(row, dict)
                and row.get("work_id") == work_id
                and row.get("type") == "anime"
                for row in matches
            ):
                raise AarError("Recommendation seeds must resolve to anime.")
            if work_id not in ids:
                ids.append(work_id)
        data = self._request(
            "/recommend",
            {
                "seed_work_ids": ids,
                "target_scope": "anime",
                "catalog": "all_sfw",
                "exclude_same_franchise": True,
                "include_adult": False,
                "limit": 12,
            },
        )
        return self._results(data.get("recommendations"))
