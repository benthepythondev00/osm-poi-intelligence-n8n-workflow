#!/usr/bin/env python3
"""Run the OpenStreetMap POI Intelligence Apify Actor and save POI lead rows, digest and CSV.

Standard library only. Used by the GitHub Action and usable as a CLI.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

DEFAULT_ENDPOINT = (
    "https://api.apify.com/v2/acts/"
    "benthepythondev~osm-poi-intelligence/run-sync-get-dataset-items"
)
ACTOR_URL = "https://apify.com/benthepythondev/osm-poi-intelligence"
OSM_LICENSE = "ODbL 1.0"
OSM_ATTRIBUTION = "© OpenStreetMap contributors"
SOURCE = "OpenStreetMap via osm-poi-intelligence"
SEEN_TTL_DAYS = 30
POI_TYPES = (
    "restaurants",
    "cafes",
    "bars",
    "hotels",
    "shops",
    "gyms",
    "banks",
    "pharmacies",
    "hospitals",
    "supermarkets",
    "gas_stations",
    "dentists",
    "doctors",
    "hairdressers",
    "beauty_salons",
    "electronics",
    "clothing",
    "real_estate",
    "car_dealers",
)
CSV_FIELDS = [
    "osm_key",
    "osm_id",
    "osm_type",
    "osm_url",
    "name",
    "name_en",
    "category",
    "amenity",
    "shop",
    "office",
    "tourism",
    "leisure",
    "building",
    "latitude",
    "longitude",
    "housenumber",
    "street",
    "city",
    "postcode",
    "country",
    "full_address",
    "phone",
    "website",
    "email",
    "opening_hours",
    "brand",
    "operator",
    "cuisine",
    "wheelchair",
    "internet_access",
    "has_phone",
    "has_website",
    "has_email",
    "has_address",
    "is_chain",
    "contact_score",
    "license",
    "attribution",
    "source",
    "scraped_at",
]


def env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise SystemExit(f"{name} must be an integer, got {raw!r}") from exc


def env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise SystemExit(f"{name} must be a number, got {raw!r}") from exc


def env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def clean(value: object) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def number_or_none(value: object):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    try:
        number = float(value)
    except (TypeError, ValueError):
        return value
    return int(number) if number.is_integer() else number


def parse_keywords(keywords: object) -> list[str]:
    raw = keywords if isinstance(keywords, list) else str(keywords or "").split(",")
    terms = [clean(term) for term in raw if clean(term)]
    for term in terms:
        if len(term) > 100:
            raise ValueError("each keyword must be 100 characters or fewer")
    return terms


def validate_input(
    *,
    poi_type: object,
    latitude: object,
    longitude: object,
    radius: object = 1000,
    max_results: object = 50,
    custom_tag: object = "",
) -> None:
    poi = clean(poi_type)
    if not poi or len(poi) > 64:
        raise ValueError("poi_type must be 1 to 64 characters")
    if isinstance(latitude, bool):
        raise ValueError("latitude must be a number between -90 and 90")
    try:
        lat = float(latitude)
    except (TypeError, ValueError) as exc:
        raise ValueError("latitude must be a number between -90 and 90") from exc
    if not -90 <= lat <= 90:
        raise ValueError("latitude must be between -90 and 90")
    if isinstance(longitude, bool):
        raise ValueError("longitude must be a number between -180 and 180")
    try:
        lon = float(longitude)
    except (TypeError, ValueError) as exc:
        raise ValueError("longitude must be a number between -180 and 180") from exc
    if not -180 <= lon <= 180:
        raise ValueError("longitude must be between -180 and 180")
    if isinstance(radius, bool):
        raise ValueError("radius must be an integer between 100 and 50000")
    try:
        radius_value = int(radius)
    except (TypeError, ValueError) as exc:
        raise ValueError("radius must be an integer between 100 and 50000") from exc
    if not 100 <= radius_value <= 50000:
        raise ValueError("radius must be between 100 and 50000")
    if isinstance(max_results, bool):
        raise ValueError("max_results must be an integer between 1 and 2000")
    try:
        max_value = int(max_results)
    except (TypeError, ValueError) as exc:
        raise ValueError("max_results must be an integer between 1 and 2000") from exc
    if not 1 <= max_value <= 2000:
        raise ValueError("max_results must be between 1 and 2000")
    tag = text(custom_tag)
    if len(tag) > 200 or any(char in tag for char in "\n\r[]"):
        raise ValueError("custom_tag must be 200 characters or fewer without line breaks or brackets")


def build_input(
    *,
    poi_type: object = "restaurants",
    latitude: object = 52.52,
    longitude: object = 13.405,
    radius: object = 1000,
    max_results: object = 50,
    custom_tag: object = "",
) -> dict:
    validate_input(
        poi_type=poi_type,
        latitude=latitude,
        longitude=longitude,
        radius=radius,
        max_results=max_results,
        custom_tag=custom_tag,
    )
    payload = {
        "poiType": clean(poi_type),
        "latitude": float(latitude),
        "longitude": float(longitude),
        "radius": int(radius),
        "maxResults": int(max_results),
    }
    tag = text(custom_tag)
    if tag:
        payload["customTag"] = tag
    return payload


def category_of(row: dict) -> str:
    for key in ("amenity", "shop", "office", "tourism", "leisure", "building"):
        value = clean(row.get(key))
        if value:
            return value
    return ""


def normalize_poi(row: dict, *, scraped_at: str | None = None) -> dict:
    address = row.get("address") if isinstance(row.get("address"), dict) else {}
    osm_type = clean(row.get("osm_type")) or "node"
    osm_id = number_or_none(row.get("osm_id"))
    housenumber = clean(address.get("housenumber"))
    street = clean(address.get("street"))
    city = clean(address.get("city"))
    postcode = clean(address.get("postcode"))
    country = clean(address.get("country"))
    locality = " ".join(part for part in (postcode, city) if part)
    full_address = ", ".join(
        part for part in (housenumber, street, locality, country) if part
    )
    phone = clean(row.get("phone"))
    website = text(row.get("website"))
    email = clean(row.get("email"))
    opening_hours = clean(row.get("opening_hours"))
    brand = clean(row.get("brand"))
    operator = clean(row.get("operator"))
    latitude = number_or_none(row.get("latitude"))
    longitude = number_or_none(row.get("longitude"))
    category = category_of(row)
    contact_score = sum(
        1
        for value in (phone, email, website, full_address, opening_hours)
        if value
    )
    return {
        "osm_key": f"{osm_type}:{osm_id}" if osm_id is not None else "",
        "osm_id": osm_id,
        "osm_type": osm_type,
        "osm_url": (
            f"https://www.openstreetmap.org/{osm_type}/{osm_id}"
            if osm_id is not None
            else ""
        ),
        "name": clean(row.get("name")),
        "name_en": clean(row.get("name_en")),
        "category": category,
        "amenity": clean(row.get("amenity")),
        "shop": clean(row.get("shop")),
        "office": clean(row.get("office")),
        "tourism": clean(row.get("tourism")),
        "leisure": clean(row.get("leisure")),
        "building": clean(row.get("building")),
        "latitude": latitude,
        "longitude": longitude,
        "housenumber": housenumber,
        "street": street,
        "city": city,
        "postcode": postcode,
        "country": country,
        "full_address": full_address,
        "phone": phone,
        "website": website,
        "email": email,
        "opening_hours": opening_hours,
        "brand": brand,
        "operator": operator,
        "cuisine": clean(row.get("cuisine")),
        "wheelchair": clean(row.get("wheelchair")),
        "internet_access": clean(row.get("internet_access")),
        "has_phone": bool(phone),
        "has_website": bool(website),
        "has_email": bool(email),
        "has_address": bool(full_address),
        "is_chain": bool(brand or operator),
        "contact_score": contact_score,
        "license": OSM_LICENSE,
        "attribution": OSM_ATTRIBUTION,
        "source": SOURCE,
        "scraped_at": clean(row.get("scraped_at"))
        or (
            scraped_at
            if scraped_at is not None
            else datetime.now(timezone.utc).isoformat()
        ),
    }


def parse_pois(
    response: object,
    *,
    keywords: object = "",
    require_phone: bool = False,
    require_email: bool = False,
    no_website_only: bool = False,
    scraped_at: str | None = None,
) -> list[dict]:
    """Accept the dataset JSON array, a single item, or a wrapped data object."""
    rows: object = response
    if isinstance(response, dict) and isinstance(response.get("data"), list):
        rows = response["data"]
    if isinstance(rows, dict):
        rows = [rows]
    if not isinstance(rows, list):
        return []
    flat: list[object] = []
    for row in rows:
        if isinstance(row, list):
            flat.extend(row)
        else:
            flat.append(row)
    terms = [term.lower() for term in parse_keywords(keywords)]
    stamp = scraped_at or datetime.now(timezone.utc).isoformat()
    seen_keys: set[str] = set()
    pois: list[dict] = []
    for row in flat:
        if not isinstance(row, dict) or row.get("status") == "no_results":
            continue
        poi = normalize_poi(row, scraped_at=stamp)
        if not poi["name"] or not poi["osm_key"]:
            continue
        searchable = " ".join(
            poi[key]
            for key in (
                "name",
                "name_en",
                "brand",
                "operator",
                "cuisine",
                "category",
                "amenity",
                "shop",
                "office",
                "tourism",
                "leisure",
                "building",
                "street",
                "city",
            )
        ).lower()
        if terms and not any(term in searchable for term in terms):
            continue
        if require_phone and not poi["has_phone"]:
            continue
        if require_email and not poi["has_email"]:
            continue
        if no_website_only and poi["has_website"]:
            continue
        if poi["osm_key"] in seen_keys:
            continue
        seen_keys.add(poi["osm_key"])
        pois.append(poi)
    pois.sort(
        key=lambda item: (
            -item["contact_score"],
            item["name"].lower(),
            item["osm_key"],
        )
    )
    return pois


def apply_seen(
    pois: list[dict],
    seen: dict,
    *,
    now_ms: int | None = None,
) -> list[dict]:
    """Drop POIs seen in the last SEEN_TTL_DAYS days and record the delivered rows."""
    now_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)
    if not isinstance(seen, dict):
        seen = {}
    cutoff = now_ms - SEEN_TTL_DAYS * 24 * 60 * 60 * 1000
    for key in list(seen):
        stamp = seen[key]
        if isinstance(stamp, bool) or not isinstance(stamp, (int, float)) or stamp < cutoff:
            del seen[key]
    fresh = []
    for poi in pois:
        key = poi["osm_key"]
        if key in seen:
            continue
        seen[key] = now_ms
        fresh.append(poi)
    return fresh


def build_scope(
    poi_type: object = "restaurants",
    latitude: object = 52.52,
    longitude: object = 13.405,
    radius: object = 1000,
    custom_tag: object = "",
    keywords: object = "",
    require_phone: bool = False,
    require_email: bool = False,
    no_website_only: bool = False,
) -> str:
    parts = [f"{clean(poi_type) or 'restaurants'} within {int(radius)} m of {latitude},{longitude}"]
    tag = text(custom_tag)
    if tag:
        parts.append(f"custom tag: {tag}")
    keyword_text = clean(keywords)
    if keyword_text:
        parts.append(f"keywords: {keyword_text}")
    flags = []
    if require_phone:
        flags.append("must have phone")
    if require_email:
        flags.append("must have email")
    if no_website_only:
        flags.append("no website")
    if flags:
        parts.append("filters: " + ", ".join(flags))
    return " | ".join(parts)


def format_digest(pois: list[dict], scope: str = "") -> str:
    plural = "place" if len(pois) == 1 else "places"
    header = f"OpenStreetMap POIs: {len(pois)} {plural}"
    if scope:
        header += f" ({scope})"
    footer = f"Data {OSM_ATTRIBUTION} ({OSM_LICENSE}).\nPowered by {ACTOR_URL}"
    if not pois:
        return f"{header}\n\n{footer}"
    lines = []
    for index, poi in enumerate(pois, start=1):
        meta = " | ".join(
            part
            for part in (
                poi.get("category") or "",
                poi.get("full_address") or "",
                f"phone {poi['phone']}" if poi.get("phone") else "",
                f"email {poi['email']}" if poi.get("email") else "",
                poi.get("website") or "",
                f"hours {poi['opening_hours']}" if poi.get("opening_hours") else "",
            )
            if part
        )
        lines.append(f"{index}. {poi.get('name') or 'Unnamed place'}\n{meta}\n{poi.get('osm_url') or ''}")
    return f"{header}\n\n" + "\n\n".join(lines) + f"\n\n{footer}"


def write_csv(path: pathlib.Path, pois: list[dict]) -> None:
    if path.parent and not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for poi in pois:
            writer.writerow(
                {key: "" if poi.get(key) is None else poi.get(key) for key in CSV_FIELDS}
            )


def request_pois(
    endpoint: str,
    payload: dict,
    token: str,
    *,
    probe: bool = False,
    timeout: int = 300,
) -> object:
    url = f"{endpoint}?timeout={timeout}&format=json&clean=true"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "User-Agent": "osm-poi-intelligence-n8n-workflow/1.0",
    }
    if probe:
        headers["X-IE-Probe"] = "1"
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout + 30) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify Actor request failed with HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Apify Actor request failed: {exc.reason}") from exc
    try:
        return json.loads(body) if body.strip() else []
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Apify Actor returned non-JSON output: {body[:200]}") from exc


def write_github_output(path: str, outputs: dict[str, str]) -> None:
    with open(path, "a", encoding="utf-8") as handle:
        for key, value in outputs.items():
            if "\n" in value:
                handle.write(f"{key}<<OSM_EOF\n{value}\nOSM_EOF\n")
            else:
                handle.write(f"{key}={value}\n")


def load_state(path: pathlib.Path) -> dict:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if isinstance(data, dict) and isinstance(data.get("seen"), dict):
        return data["seen"]
    return data if isinstance(data, dict) else {}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the OpenStreetMap POI Intelligence Actor and save POI lead rows.")
    parser.add_argument("--token", default=os.environ.get("APIFY_TOKEN") or os.environ.get("OSM_APIFY_TOKEN"))
    parser.add_argument("--poi-type", default=os.environ.get("OSM_POI_TYPE", "restaurants"))
    parser.add_argument("--latitude", type=float, default=env_float("OSM_LATITUDE", 52.52))
    parser.add_argument("--longitude", type=float, default=env_float("OSM_LONGITUDE", 13.405))
    parser.add_argument("--radius", type=int, default=env_int("OSM_RADIUS", 1000))
    parser.add_argument("--custom-tag", default=os.environ.get("OSM_CUSTOM_TAG", ""))
    parser.add_argument("--max-results", type=int, default=env_int("OSM_MAX_RESULTS", 50))
    parser.add_argument("--keywords", default=os.environ.get("OSM_KEYWORDS", ""))
    parser.add_argument(
        "--require-phone",
        action="store_true",
        default=env_bool("OSM_REQUIRE_PHONE", False),
        help="Keep only POIs that have a phone number",
    )
    parser.add_argument(
        "--require-email",
        action="store_true",
        default=env_bool("OSM_REQUIRE_EMAIL", False),
        help="Keep only POIs that have an email address",
    )
    parser.add_argument(
        "--no-website-only",
        action="store_true",
        default=env_bool("OSM_NO_WEBSITE_ONLY", False),
        help="Keep only POIs without a website tag",
    )
    parser.add_argument(
        "--state-file",
        default=os.environ.get("OSM_STATE_FILE", ""),
        help="Optional JSON file remembering delivered OSM keys for 30 days",
    )
    parser.add_argument("--output", default=os.environ.get("OSM_OUTPUT_PATH", "osm-pois.json"))
    parser.add_argument("--csv", default=os.environ.get("OSM_CSV_PATH", ""))
    parser.add_argument("--github-output", default="")
    parser.add_argument("--endpoint", default=os.environ.get("OSM_ENDPOINT", DEFAULT_ENDPOINT))
    parser.add_argument("--probe", action="store_true", help="Add the X-IE-Probe header for live QA checks")
    parser.add_argument("--dry-run", action="store_true", help="Print the Actor input and exit without a request")
    args = parser.parse_args(argv)

    try:
        payload = build_input(
            poi_type=args.poi_type,
            latitude=args.latitude,
            longitude=args.longitude,
            radius=args.radius,
            max_results=args.max_results,
            custom_tag=args.custom_tag,
        )
        terms = parse_keywords(args.keywords)
    except ValueError as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2

    filters = {
        "keywords": terms,
        "requirePhone": bool(args.require_phone),
        "requireEmail": bool(args.require_email),
        "noWebsiteOnly": bool(args.no_website_only),
    }
    if args.dry_run:
        print(json.dumps({"endpoint": args.endpoint, "input": payload, "filters": filters}, indent=2))
        return 0

    if not args.token:
        print("Set APIFY_TOKEN or pass --token", file=sys.stderr)
        return 2

    try:
        response = request_pois(args.endpoint, payload, args.token, probe=args.probe)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    pois = parse_pois(
        response,
        keywords=args.keywords,
        require_phone=args.require_phone,
        require_email=args.require_email,
        no_website_only=args.no_website_only,
    )
    if args.state_file:
        state_path = pathlib.Path(args.state_file)
        seen = load_state(state_path)
        pois = apply_seen(pois, seen)
        if state_path.parent and not state_path.parent.exists():
            state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps({"seen": seen}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    scope = build_scope(
        args.poi_type,
        args.latitude,
        args.longitude,
        args.radius,
        args.custom_tag,
        args.keywords,
        args.require_phone,
        args.require_email,
        args.no_website_only,
    )
    digest = format_digest(pois, scope)
    output_path = pathlib.Path(args.output)
    if output_path.parent and not output_path.parent.exists():
        output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(pois, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    outputs = {"count": str(len(pois)), "digest": digest, "output_path": str(output_path)}
    if args.csv:
        csv_path = pathlib.Path(args.csv)
        write_csv(csv_path, pois)
        outputs["csv_path"] = str(csv_path)

    print(digest)
    print(f"\nSaved {len(pois)} POI rows to {output_path}")
    if args.github_output:
        write_github_output(args.github_output, outputs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
