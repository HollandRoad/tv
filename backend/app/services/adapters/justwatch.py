"""
JustWatch platform adapter — uses the JustWatch GraphQL API.

Searches JustWatch's catalog to detect whether program titles are available
on streaming platforms (SVOD/AVOD/FVOD) in specified countries.

Note: JustWatch's API is undocumented and may change without notice.
"""
import asyncio
import logging
from datetime import date

import httpx

from app.services.adapters.base import BaseAdapter, EPGEntry

logger = logging.getLogger(__name__)

# Short provider code → display name.
# The display name is matched against the "clearName" field in the GraphQL response.
PROVIDER_NAMES: dict[str, str] = {
    "nfx": "Netflix",
    "prv": "Amazon Prime Video",
    "dnp": "Disney+",
    "atp": "Apple TV+",
    "hbm": "Max",
    "hlu": "Hulu",
    "mgl": "MUBI",
    "wow": "WOW",
    "sky": "Sky Go",
    "plv": "Pluto TV",
    "cru": "Crunchyroll",
    "par": "Paramount+",
    "pct": "Peacock",
}

# GraphQL monetizationType enum → our platform_type values (RENT/BUY are skipped)
MONETIZATION_TO_PLATFORM: dict[str, str] = {
    "FLATRATE": "svod",
    "ADS": "avod",
    "FREE": "fvod",
}

# ISO country code → JustWatch locale (used only to derive the language code)
COUNTRY_TO_LOCALE: dict[str, str] = {
    # Western Europe
    "FR": "fr_FR", "GB": "en_GB", "DE": "de_DE", "ES": "es_ES",
    "IT": "it_IT", "NL": "nl_NL", "BE": "fr_BE", "CH": "de_CH",
    "PT": "pt_PT", "AT": "de_AT", "IE": "en_IE", "LU": "fr_LU",
    # Northern Europe
    "SE": "sv_SE", "NO": "nb_NO", "DK": "da_DK", "FI": "fi_FI",
    # Eastern Europe
    "PL": "pl_PL", "CZ": "cs_CZ", "HU": "hu_HU", "RO": "ro_RO",
    "GR": "el_GR", "SK": "sk_SK", "HR": "hr_HR", "RS": "sr_RS", "BG": "bg_BG",
    # North America
    "US": "en_US", "CA": "en_CA",
    # Latin America
    "BR": "pt_BR", "MX": "es_MX", "AR": "es_AR", "CO": "es_CO", "CL": "es_CL",
    # Asia-Pacific
    "AU": "en_AU", "NZ": "en_NZ", "JP": "ja_JP", "KR": "ko_KR",
    "IN": "en_IN", "SG": "en_SG", "ID": "id_ID", "TH": "th_TH",
    "MY": "ms_MY", "PH": "en_PH",
    # Middle East & Africa
    "TR": "tr_TR", "ZA": "en_ZA", "IL": "he_IL",
}

# Some locale language prefixes aren't valid JustWatch Language enum values — map to safe fallbacks
_LANGUAGE_FALLBACKS: dict[str, str] = {
    "nb": "no",  # Norwegian Bokmål → Norwegian
    "ms": "en",  # Malay — not in JustWatch enum
    "sr": "en",  # Serbian — not in JustWatch enum
}

_GRAPHQL_URL = "https://apis.justwatch.com/graphql"

# Used for catalog title lookups (no pagination needed — top-5 is enough)
_SEARCH_QUERY = """
query GetSearchTitles(
  $searchTitleFilter: TitleFilter!
  $country: Country!
  $language: Language!
  $first: Int!
) {
  popularTitles(
    country: $country
    first: $first
    filter: $searchTitleFilter
  ) {
    edges {
      node {
        ... on Movie {
          content(country: $country, language: $language) {
            title
            originalTitle
          }
          offers(country: $country, platform: WEB) {
            monetizationType
            package {
              clearName
            }
          }
        }
        ... on Show {
          content(country: $country, language: $language) {
            title
            originalTitle
          }
          offers(country: $country, platform: WEB) {
            monetizationType
            package {
              clearName
            }
          }
        }
      }
    }
  }
}
"""

# Used for full-platform browsing — supports cursor pagination
_BROWSE_QUERY = """
query BrowseProviderTitles(
  $searchTitleFilter: TitleFilter!
  $country: Country!
  $language: Language!
  $first: Int!
  $after: String
) {
  popularTitles(
    country: $country
    first: $first
    after: $after
    filter: $searchTitleFilter
  ) {
    edges {
      node {
        ... on Movie {
          content(country: $country, language: $language) {
            title
            originalTitle
          }
          offers(country: $country, platform: WEB) {
            monetizationType
            package {
              clearName
            }
          }
        }
        ... on Show {
          content(country: $country, language: $language) {
            title
            originalTitle
          }
          offers(country: $country, platform: WEB) {
            monetizationType
            package {
              clearName
            }
          }
        }
      }
    }
    pageInfo {
      hasNextPage
      endCursor
    }
  }
}
"""

_HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Origin": "https://www.justwatch.com",
    "Referer": "https://www.justwatch.com/",
}


class JustWatchAdapter(BaseAdapter):
    """
    Catalog availability adapter for streaming platforms via JustWatch.

    Usage:
        adapter = JustWatchAdapter(providers=["nfx", "prv"], countries=["FR", "GB"])
        entries = await adapter.fetch_entries(date.today(), titles=["Titanic", "Avatar"])
    """
    source_name = "justwatch"

    def __init__(self, providers: list[str], countries: list[str]) -> None:
        self.providers = providers
        self.countries = countries
        # Lowercase set of target provider display names for matching against clearName
        self._target_names: set[str] = {
            PROVIDER_NAMES[pid].lower() for pid in providers if pid in PROVIDER_NAMES
        }

    @classmethod
    def from_config(cls, providers_str: str, countries_str: str) -> "JustWatchAdapter":
        """Build from comma-separated config strings."""
        providers = [p.strip() for p in providers_str.split(",") if p.strip()]
        countries = [c.strip() for c in countries_str.split(",") if c.strip()]
        return cls(providers=providers, countries=countries)

    async def fetch_entries(self, for_date: date, *, titles: list[str]) -> list[EPGEntry]:
        """Search for specific catalog titles — used for targeted compliance checks."""
        entries: list[EPGEntry] = []
        async with httpx.AsyncClient(timeout=30.0, headers=_HEADERS) as client:
            for country in self.countries:
                locale = COUNTRY_TO_LOCALE.get(country, "en_US")
                lang_prefix = locale.split("_")[0]
                language = _LANGUAGE_FALLBACKS.get(lang_prefix, lang_prefix)
                for title in titles:
                    new_entries = await self._search_title(client, country, language, title, for_date)
                    entries.extend(new_entries)
        return entries

    async def fetch_all_entries(
        self,
        for_date: date,
        *,
        max_per_country: int = 500,
        queue: asyncio.Queue | None = None,
        progress_start: float = 0.0,
        progress_end: float = 1.0,
    ) -> list[EPGEntry]:
        """Browse ALL titles available on the configured providers, paginating through results."""
        entries: list[EPGEntry] = []
        n = len(self.countries)
        async with httpx.AsyncClient(timeout=60.0, headers=_HEADERS) as client:
            for i, country in enumerate(self.countries):
                locale = COUNTRY_TO_LOCALE.get(country, "en_US")
                lang_prefix = locale.split("_")[0]
                language = _LANGUAGE_FALLBACKS.get(lang_prefix, lang_prefix)
                country_start = progress_start + (i / n) * (progress_end - progress_start)
                country_end = progress_start + ((i + 1) / n) * (progress_end - progress_start)
                new_entries = await self._browse_country(
                    client, country, language, for_date, max_per_country,
                    queue=queue, progress_start=country_start, progress_end=country_end,
                )
                entries.extend(new_entries)
        return entries

    async def _browse_country(
        self,
        client: httpx.AsyncClient,
        country: str,
        language: str,
        for_date: date,
        max_titles: int,
        queue: asyncio.Queue | None = None,
        progress_start: float = 0.0,
        progress_end: float = 1.0,
    ) -> list[EPGEntry]:
        """Paginate through all popular titles for the configured providers in one country."""
        entries: list[EPGEntry] = []
        seen: set[tuple[str, str]] = set()
        after: str | None = None
        page_num = 0
        _ASSUMED_PAGES = 5
        providers_label = ", ".join(PROVIDER_NAMES.get(p, p) for p in self.providers[:2])
        if len(self.providers) > 2:
            providers_label += f" +{len(self.providers) - 2}"

        while len(entries) < max_titles:
            page_num += 1
            if queue:
                page_frac = min((page_num - 1) / _ASSUMED_PAGES, 0.9)
                await queue.put({
                    "type": "step", "source": "justwatch",
                    "message": f"Browsing {providers_label} in {country} — page {page_num}…",
                    "progress": progress_start + page_frac * (progress_end - progress_start),
                })
            batch = min(100, max_titles - len(entries))
            payload = {
                "operationName": "BrowseProviderTitles",
                "query": _BROWSE_QUERY,
                "variables": {
                    "searchTitleFilter": {"packages": self.providers},
                    "country": country,
                    "language": language,
                    "first": batch,
                    "after": after,
                },
            }
            try:
                response = await client.post(_GRAPHQL_URL, json=payload)
                response.raise_for_status()
                data = response.json()
            except httpx.HTTPStatusError as exc:
                logger.warning("JustWatch browse HTTP %s in %s", exc.response.status_code, country)
                break
            except Exception as exc:
                logger.warning("JustWatch browse error in %s: %s", country, exc)
                break

            if "errors" in data:
                logger.warning("JustWatch browse GraphQL errors in %s: %s", country, data["errors"])
                break

            popular = ((data.get("data") or {}).get("popularTitles") or {})
            edges = popular.get("edges") or []
            page_info = popular.get("pageInfo") or {}

            for edge in edges:
                node = edge.get("node") or {}
                content = node.get("content") or {}
                item_title: str = content.get("title") or content.get("originalTitle") or ""
                if not item_title:
                    continue

                for offer in node.get("offers") or []:
                    monetization: str = (offer.get("monetizationType") or "").upper()
                    platform_type = MONETIZATION_TO_PLATFORM.get(monetization)
                    if platform_type is None:
                        continue

                    clear_name: str = (offer.get("package") or {}).get("clearName", "")
                    if clear_name.lower() not in self._target_names:
                        continue

                    key = (item_title, clear_name)
                    if key in seen:
                        continue
                    seen.add(key)

                    entries.append(EPGEntry(
                        raw_title=item_title,
                        channel=clear_name,
                        air_date=for_date,
                        air_time=None,
                        country=country,
                        platform_type=platform_type,
                        source=self.source_name,
                    ))

            if not page_info.get("hasNextPage"):
                break
            after = page_info.get("endCursor")
            if not after:
                break

        logger.info("JustWatch browse: %d entries for %s in %s", len(entries), self.providers, country)
        return entries

    async def _search_title(
        self,
        client: httpx.AsyncClient,
        country: str,
        language: str,
        title: str,
        for_date: date,
    ) -> list[EPGEntry]:
        payload = {
            "operationName": "GetSearchTitles",
            "query": _SEARCH_QUERY,
            "variables": {
                "searchTitleFilter": {"searchQuery": title},
                "country": country,
                "language": language,
                "first": 5,
            },
        }
        try:
            response = await client.post(_GRAPHQL_URL, json=payload)
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPStatusError as exc:
            logger.warning(
                "JustWatch HTTP %s for %r in %s", exc.response.status_code, title, country
            )
            return []
        except Exception as exc:
            logger.warning("JustWatch request error for %r in %s: %s", title, country, exc)
            return []

        if "errors" in data:
            logger.warning("JustWatch GraphQL errors for %r in %s: %s", title, country, data["errors"])
            return []

        edges = ((data.get("data") or {}).get("popularTitles") or {}).get("edges") or []

        entries: list[EPGEntry] = []
        seen: set[tuple[str, str, str]] = set()

        for edge in edges:
            node = edge.get("node") or {}
            content = node.get("content") or {}
            item_title: str = content.get("title") or content.get("originalTitle") or ""
            if not item_title:
                continue

            for offer in node.get("offers") or []:
                # Normalize to uppercase to handle any API casing inconsistency
                monetization: str = (offer.get("monetizationType") or "").upper()
                platform_type = MONETIZATION_TO_PLATFORM.get(monetization)
                if platform_type is None:
                    continue  # skip RENT/BUY

                clear_name: str = (offer.get("package") or {}).get("clearName", "")
                if clear_name.lower() not in self._target_names:
                    continue

                key = (item_title, clear_name, country)
                if key in seen:
                    continue
                seen.add(key)

                entries.append(EPGEntry(
                    raw_title=item_title,
                    channel=clear_name,
                    air_date=for_date,
                    air_time=None,
                    country=country,
                    platform_type=platform_type,
                    source=self.source_name,
                ))

        return entries
