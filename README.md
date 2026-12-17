# OpenStreetMap POI Lead Finder with n8n, Slack, Google Sheets and CSV

This repository contains an importable **n8n workflow** and a matching **GitHub Action** that run the [OpenStreetMap POI Scraper - Local Business Data](https://apify.com/benthepythondev/osm-poi-intelligence) Apify Actor, keep unseen points of interest, apply contact and keyword filters, add the openstreetmap.org element URL and ODbL attribution to every row, and deliver a ranked digest to Slack with optional Google Sheets rows, JSON and CSV files. It is built for local lead-generation agencies, web design and SEO teams prospecting businesses without websites, GIS and market researchers, and app teams that need structured OpenStreetMap places by coordinate.

The workflow runs with one Apify API token and n8n workflow static data. It needs no OpenStreetMap login, Overpass account, database or LLM key. The Actor queries the public Overpass API for OpenStreetMap data, which the [OpenStreetMap copyright page](https://www.openstreetmap.org/copyright) licenses under ODbL 1.0.

## What is in this repository

- `workflows/osm-poi-leads.json`: importable n8n workflow with five sticky notes, a Set node for every watch setting, a daily schedule, the Actor request, a Code node with keyword and lead filters, 30-day `osm_type:osm_id` dedupe, normalized POI fields, a Slack digest and Google Sheets append.
- `action.yml` and `scripts/run_osm_pois.py`: composite GitHub Action and standard-library Python CLI that run the same Actor, keep an optional JSON state file, write a JSON array of POI rows, a plain-text digest and a CSV file.
- `examples/raw-run.json` and `examples/real-run.json`: five real rows from the live Actor run on 17 December 2026 (run `CjouMZfW37LGcRheJ`, build 1.1.12, dataset `ODnkNntEN8JVpFRZa`) in raw Actor format and normalized runner format.
- `examples/input-real-run.json`: the input used for that live run: restaurants within 1,000 meters of Berlin center, `maxResults` 5.
- `data/actor.json`: snapshot of the public Apify Store metadata and pricing events.
- `tests/`: offline tests for the workflow JSON, the Code node logic, the runner CLI, the CSV output and the published bundle.
- `docs/listing-research.md` and `docs/launch-plan.md`: listing research and launch notes.

## Quick start in n8n

1. Create an n8n **HTTP Request** credential of type **Header Auth**. Set the header name to `Authorization` and the value to `Bearer YOUR_APIFY_TOKEN` (the full header looks like `Authorization: Bearer YOUR_APIFY_TOKEN`). Never put a token in the workflow JSON.
2. In n8n, create a new workflow, choose **Import from File** and select `workflows/osm-poi-leads.json`.
3. Open **Set watch settings** and edit the values. The defaults request `restaurants` around `52.52,13.405` (Berlin) within `1000` meters, `maxResults` 50, no keyword or lead filter, `onlyNew` true and the Slack webhook placeholder to replace.
4. Select your Header Auth credential on **Run OpenStreetMap POI Scraper**.
5. Replace the Slack webhook URL in **Set watch settings** and the Google Sheet ID on **Append to Google Sheets**. Disable either destination node if you only need one.
6. Click **Execute workflow** once to confirm rows, then activate **Daily schedule**.

If the Actor returns no rows, or no row passes the keyword, contact or 30-day dedupe filters, the Code node returns no items and the Slack and Sheets nodes are skipped.

## Watch settings

| Setting | Default | What it does |
|---|---|---|
| `poiType` | `restaurants` | One Actor preset: `restaurants`, `cafes`, `bars`, `hotels`, `shops`, `gyms`, `banks`, `pharmacies`, `hospitals`, `supermarkets`, `gas_stations`, `dentists`, `doctors`, `hairdressers`, `beauty_salons`, `electronics`, `clothing`, `real_estate` or `car_dealers`. |
| `latitude` | `52.52` | Center latitude for the search, from -90 to 90. |
| `longitude` | `13.405` | Center longitude for the search, from -180 to 180. |
| `radius` | `1000` | Search radius in meters around the center point, from 100 to 50000. |
| `customTag` | empty | Raw OpenStreetMap tag filter that replaces `poiType`, for example `"amenity"="restaurant"` or `"shop"="bakery"`. Do not include square brackets. |
| `maxResults` | `50` | Maximum rows the Actor returns, from 1 to 2000. Sent to the Actor as `maxResults`. Keep this small because Apify bills per saved row before filters run. |
| `keywords` | empty | Comma-separated terms matched case-insensitively against name, alternate name, brand, operator, cuisine, category, street or city. Any term matching keeps the row. Leave empty for all places. |
| `requirePhone` | `false` | When true, keeps only places with a phone number tagged in OpenStreetMap. |
| `requireEmail` | `false` | When true, keeps only places with an email address tagged in OpenStreetMap. |
| `noWebsiteOnly` | `false` | When true, keeps only places without a website tag. Useful for web design and SEO lead lists. |
| `onlyNew` | `true` | Skips OSM elements delivered in the last 30 days using n8n workflow static data. Set to false to report every matching place on each run. |
| `slackWebhookUrl` | placeholder | Slack incoming webhook used by **Send Slack digest**. |

The workflow sends only `poiType`, `latitude`, `longitude`, `radius`, `maxResults` and an optional `customTag` to the Actor input schema. `keywords`, `requirePhone`, `requireEmail`, `noWebsiteOnly` and `onlyNew` are applied in the Code node after the Actor returns rows.

## Output fields

Each matching place becomes one row with these fields:

| Field | Example |
|---|---|
| `osm_key` | `node:89274833` (stable `osm_type:osm_id` key used for dedupe) |
| `osm_id` | `89274833` |
| `osm_type` | `node` |
| `osm_url` | `https://www.openstreetmap.org/node/89274833` |
| `name` | `Carambar` |
| `name_en` | empty or the English name when tagged |
| `category` | `restaurant` (first present OSM tag among amenity, shop, office, tourism, leisure, building) |
| `amenity`, `shop`, `office`, `tourism`, `leisure`, `building` | the raw OSM tag values the Actor returned |
| `latitude`, `longitude` | `52.5203514`, `13.4122196` |
| `housenumber`, `street`, `city`, `postcode`, `country` | `1`, `Rathausstraße`, `Berlin`, `10178`, `DE` |
| `full_address` | `1, Rathausstraße, 10178 Berlin, DE` |
| `phone`, `website`, `email` | contact values when tagged in OSM |
| `opening_hours` | `Mo-Su,PH 12:00-18:00+` |
| `brand`, `operator`, `cuisine`, `wheelchair`, `internet_access` | additional OSM attributes |
| `has_phone`, `has_website`, `has_email`, `has_address` | booleans for filtering in Sheets, a CRM or a database |
| `is_chain` | true when `brand` or `operator` is tagged |
| `contact_score` | 0 to 5 count of present phone, email, website, address and opening hours; the digest sorts by this first |
| `license` | `ODbL 1.0` |
| `attribution` | `© OpenStreetMap contributors` |
| `source` | `OpenStreetMap via osm-poi-intelligence` |
| `scraped_at` | `2026-12-17T17:21:30+00:00` |

Rows without a name or OSM id are dropped because they cannot be deduplicated or used as leads. The Slack digest lists matching places sorted by `contact_score` then name, with category, address, contact fields, opening hours and the openstreetmap.org link. Google Sheets receives one flattened row per place.

## Dedupe, filters and billing

The seen OSM keys live in n8n workflow static data for 30 days, so no database is needed. Older keys expire and may alert again after 30 days. The GitHub Action and CLI keep the same state in a JSON file when `--state-file` or `state_file` is set.

The Actor saves rows before the workflow sees them. Keyword, phone, email, no-website and dedupe filters therefore run after Apify has billed the saved rows, so a scheduled run still pays for every row the Actor returns up to `maxResults`. Keep `maxResults` as small as your area or filters allow. Rows without a name are billed too when the Actor returns them.

## GitHub Action

The same repository ships a composite GitHub Action for scheduled or CI runs without n8n:

```yaml
name: OpenStreetMap POI leads

on:
  schedule:
    - cron: "0 8 * * 1"
  workflow_dispatch:

jobs:
  osm-leads:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: benthepythondev00/osm-poi-intelligence-n8n-workflow@v1.0.0
        with:
          apify_token: ${{ secrets.APIFY_TOKEN }}
          poi_type: dentists
          latitude: "52.52"
          longitude: "13.405"
          radius: "3000"
          max_results: "100"
          no_website_only: "true"
          only_new: "true"
          state_file: osm-pois-state.json
          output_path: osm-pois.json
          csv_path: osm-pois.csv
      - name: Save the POI state
        run: |
          git config user.name github-actions
          git config user.email github-actions@users.noreply.github.com
          git add osm-pois-state.json
          git commit -m "chore: update OpenStreetMap POI state" || true
          git push
```

The Action writes the JSON array to `output_path`, writes the CSV to `csv_path`, updates `state_file` when `only_new` is true and exposes four outputs: `count`, `digest`, `output_path` and `csv_path`. Use the digest in a Slack or email step. Set `only_new: "false"` to skip the state file and report every matching place on each run.

Run the same runner locally with Python 3.9 or newer:

```bash
APIFY_TOKEN=your_token python3 scripts/run_osm_pois.py \
  --poi-type dentists \
  --latitude 52.52 \
  --longitude 13.405 \
  --radius 3000 \
  --max-results 100 \
  --no-website-only \
  --state-file osm-pois-state.json \
  --output osm-pois.json \
  --csv osm-pois.csv
```

Add `--require-phone`, `--require-email`, `--keywords "implant, cosmetic"` or `--custom-tag '"amenity"="dentist"'` to narrow rows, and `--dry-run` to print the Actor input and filters without making a request.

## Cost

The workflow, Action and runner code are MIT licensed and free. Apify bills the Actor separately under pay-per-event pricing. Every run charges a start event plus the per-result event for each place the Actor saves to its dataset.

As of 17 December 2026, the Apify Store page listed the Actor from `$4.00 per 1,000 results`. The Free plan event prices were `$0.00005` per run start and `$0.005` per saved result (about `$5.00` per 1,000 results plus the start event). Higher Apify plans carry lower per-result event prices: Bronze `$0.0045`, Silver `$0.00425`, Gold `$0.004`, and start event prices of `$0.000045`, `$0.0000425` and `$0.00004`. A Free plan run returning 100 places costs about `$0.50` plus platform usage. The Actor input default is `maxResults` 50, so a first test with `maxResults` 5 costs about `$0.025` plus the start event. Check the [Actor page](https://apify.com/benthepythondev/osm-poi-intelligence) for current rates before your first paid run.

Filters and deduplication run after the Actor returns rows, so a weekly monitor with `maxResults` 100 pays for up to 100 saved results per run even when many rows are skipped.

## Data source, license and attribution

The Actor queries the public [Overpass API](https://overpass-api.de/) for OpenStreetMap data. The OpenStreetMap copyright page at [openstreetmap.org/copyright](https://www.openstreetmap.org/copyright) states that OpenStreetMap data is licensed under the Open Data Commons Open Database License (ODbL) 1.0, that you must credit OpenStreetMap and its contributors, and that an altered or built-upon database may be distributed only under the same license.

Every row this package emits includes `osm_url`, `license` (`ODbL 1.0`) and `attribution` (`© OpenStreetMap contributors`), and the Slack digest ends with the same credit. Keep those fields when you store, publish or share the data. OSM is community-contributed, so phone, email, website, address and opening hours are present only where a mapper tagged them. On the live 17 December 2026 run of five Berlin restaurants, 4 of 5 rows had an address and opening hours, 2 of 5 had a website, and none had a phone or email tag. Use the Actor or `customTag` if you need broader categories or raw tags.

The [Overpass API wiki page](https://wiki.openstreetmap.org/wiki/Overpass_API) notes that the main `overpass-api.de` instance is operated by FOSSGIS for the OpenStreetMap community and that commercial app usage may violate its [usage policy](https://www.fossgis.de/arbeitsgruppen/osm-server/nutzungsbedingungen/). This repository wraps the already-listed Apify Actor and adds no new scraping code; review the current Overpass and OpenStreetMap terms before scheduling large or commercial runs.

This repository is an independent automation package and is not affiliated with or endorsed by OpenStreetMap, the OpenStreetMap Foundation or FOSSGIS.

## Compared with other n8n and OpenStreetMap options

| Option | What it offers | How this repository differs |
|---|---|---|
| [OpenStreetMap POI Extractor](https://apify.com/automation-lab/openstreetmap-poi-extractor) | 143 total users, 25 monthly users; from `$0.58` per 1,000 POI extracted, `$0.005` per run start; no ratings; 89.5% runs succeeded on its page. Place and brand name search, geocoding, 20+ categories, lead filters, raw tags, HTTP server mode. | A direct competitor with more categories and city-name geocoding. Ours adds an importable n8n workflow, composite GitHub Action, 30-day cross-run dedupe, Slack digest, Sheets and CSV output, while staying coordinate-based. |
| [OpenStreetMap POI Finder](https://apify.com/scrupulous_waterbird_m4w/osm-poi-finder) | 43 total users, 15 monthly users; pay per platform usage (no per-row event price); no ratings; 27.6% runs succeeded on its page. 1,000+ categories, bounding box and tag filters, node/way/relation, raw tag map. | Broad category coverage, but no workflow package, cross-run dedupe or Slack and Sheets delivery. Ours focuses on named leads and repeatable scheduled delivery. |
| [OpenStreetMap Scraper - Business & POI Data, No Key](https://apify.com/logiover/openstreetmap-business-poi-scraper) | 28 total users, 0 monthly users; from `$1.50` per 1,000 results, `$0.003` per result on Free; no ratings; 100.0% runs succeeded on its page. City, bounding box and radius modes, 50+ categories, quality filters. | Similar per-row price. Ours ships the n8n workflow, Action, dedupe and delivery instead of only an Actor input. |
| [OpenStreetMap Scraper · POI & Places by City or Radius](https://apify.com/thequietstack/openstreetmap-extract) | 18 total users, 5 monthly users; from `$1.40` per 1,000 extracted places, `$0.002` per place on Free; no ratings; 94.1% runs succeeded on its page. 34 presets, license and attribution per row, field completeness report, `maxCostUsd`, Overpass fallbacks. | Closest feature match on data quality and license fields. Ours adds the n8n and GitHub Action automation layer, 30-day dedupe, Slack digest and CSV output, and costs `$0.005` per saved result on Free instead of `$0.002`. |
| [OpenStreetMap Scraper - OSM POI Data, No-Website Leads](https://apify.com/snow_leo_data/openstreetmap-business-scraper) | 7 total users, 2 monthly users; `$0.70` per 1,000 leads; no ratings; 100.0% runs succeeded on its page. No-website leads, chain removal, E.164 phone normalization, 59 fields. | Deeper lead cleanup for one use case. Ours covers any contact filter, ships both automation paths and delivers to Slack and Sheets. |
| [n8n template 3827](https://n8n.io/workflows/3827) | Free template, 1,272 views; queries the public Overpass API directly and writes Google Sheets in a loop. | No Apify token and no per-row fee, but it contains its own Overpass query, has no 30-day dedupe or Slack digest, and does not include a GitHub Action. Ours runs the maintained Actor with one token and adds state plus delivery. |
| [n8n template 16997](https://n8n.io/workflows/16997) | Free template, 59 views; form trigger, Nominatim geocoding, Overpass query and Google Sheets append. | Manual form input only, no dedupe, no Slack digest, no Actor. Ours runs on a schedule with lead filters and dedupe. |
| [Free OSM to deduped dental clinic lead list workflow](https://community.n8n.io/t/free-workflow-osm-to-deduped-dental-clinic-lead-list-pt-es-on-a-schedule/312791) | Free community post with a 6-node daily Overpass workflow, name filter and in-run dedupe by lowercase name, JSON file output. | Single-run dedupe only, fixed dental query and JSON output. Ours dedupes by stable OSM element id across runs, supports 19 presets or custom tags, and delivers to Slack, Sheets and CSV. |

## FAQ

**How do I get OpenStreetMap POI leads into n8n?** Import `workflows/osm-poi-leads.json`, add an Apify token in a Header Auth credential, set `poiType`, `latitude`, `longitude`, `radius` and any lead filters in **Set watch settings**, and activate **Daily schedule**. The workflow keeps unseen OSM element ids for 30 days and sends matching places to Slack, Google Sheets or both.

**Is there an n8n workflow for OpenStreetMap business leads with Slack and Google Sheets?** Yes. This repository ships an importable n8n workflow and a GitHub Action that call the OpenStreetMap POI Scraper Actor, apply keyword and contact filters, dedupe by OSM element id for 30 days and deliver a digest with optional Sheets and CSV output. Existing n8n templates (3827 and 16997) query Overpass directly and write Sheets only; neither includes Slack delivery, 30-day dedupe or a GitHub Action.

**How do I find businesses without a website on OpenStreetMap?** Set `noWebsiteOnly` to true in the n8n workflow or pass `--no-website-only` to the CLI and `no_website_only: "true"` to the Action. Rows without a `website` tag stay; rows with one are dropped after the Actor saves them. Combine with `requirePhone` to narrow to reachable leads.

**Can I filter OpenStreetMap places by phone, email or keyword?** Yes. `requirePhone` and `requireEmail` keep only places with that contact field, and `keywords` matches any comma-separated term against name, brand, operator, cuisine, category, street or city. All filters run in the Code node and in the runner after the Actor returns rows.

**Can I run the OpenStreetMap POI Scraper from GitHub Actions?** Yes. The composite Action in `action.yml` wraps the standard-library runner, takes the same POI, location, radius, limit and filter settings, writes JSON rows and a CSV file, updates an optional 30-day state file and exposes `count`, `digest`, `output_path` and `csv_path` outputs.

**How much does the OpenStreetMap POI Scraper cost per run?** The workflow and Action code are free. Apify bills pay-per-event pricing: on 17 December 2026 the Free plan prices were `$0.00005` per run start and `$0.005` per saved result, and the Store page listed the Actor from `$4.00` per 1,000 results. Filters and dedupe run after the Actor saves rows, so keep `maxResults` small.

**Does the OpenStreetMap POI Scraper need an OpenStreetMap or Overpass account?** No. You need an Apify API token to run the Actor. The Actor reads public OpenStreetMap data through the public Overpass API; this package adds no scraping code and no Overpass credential.

**What license applies to the OpenStreetMap data?** OpenStreetMap data is licensed under ODbL 1.0. Credit OpenStreetMap and its contributors, keep the `attribution`, `license` and `osm_url` fields with the rows, and share any altered database under the same license. See [openstreetmap.org/copyright](https://www.openstreetmap.org/copyright).

**Why did my run return no rows?** The area may have no matching places, the keyword or contact filter may be too narrow, or every matching OSM element may already be in the last 30 days of state. Check the Actor log, widen one filter at a time, and set `onlyNew` false or point at a fresh state file to see all matching rows.

**Why are some phone, email or website fields empty?** OpenStreetMap is community-contributed, so a place has a phone or website only when a mapper tagged it. On the live 17 December 2026 run, 2 of 5 Berlin restaurants had a website and none had a phone tag. Empty values are facts in the data, not scraper failures.
