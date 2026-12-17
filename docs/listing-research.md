# Listing research: OpenStreetMap POI Lead Finder with n8n, Slack, Google Sheets and CSV (github)

Date: 2026-12-17
Store: github

## Search terms

- `openstreetmap n8n`: rank before: not found of 23 (GitHub repository search 2026-12-17; n8n template search `openstreetmap` returned `totalWorkflows: 3`: 3827, 16997 and 25008, where 25008 is a GPX route planner and none wraps this Actor)
- `osm n8n`: rank before: not found of 5 (GitHub repository search 2026-12-17; n8n template search `osm` returned `totalWorkflows: 0`)
- `overpass n8n`: rank before: not found of 8 (GitHub repository search 2026-12-17; n8n template search `overpass` returned `totalWorkflows: 0`)
- `poi n8n`: rank before: not found of 21 (GitHub repository search 2026-12-17; n8n template search `poi` returned `totalWorkflows: 10`, all unrelated to OpenStreetMap places)
- `local business n8n`: rank before: not found of 152 (GitHub repository search 2026-12-17; n8n template search `local business` returned `totalWorkflows: 28`, none OpenStreetMap based)
- Apify Store rank for our Actor `benthepythondev/osm-poi-intelligence` (Apify Store API search 2026-12-17, total capped at 20): `poi scraper`: #6 of 20; `osm poi`: #15 of 20; `openstreetmap`: not found of 20; `overpass`: not found of 20; `local business data`: not found of 20

## Rivals

- [OpenStreetMap POI Extractor - OSM Places & Business Leads](https://apify.com/automation-lab/openstreetmap-poi-extractor): "Extract places from OpenStreetMap (OSM) with the Overpass API: restaurants, hotels, shops, hospitals and 20+ categories, or any brand or name, by city + radius or bounding box."; from $0.58 per 1,000 POI extracted plus $0.005 per run start; 143 total users, 25 monthly users, no ratings, 89.5% runs succeeded; leads with city and brand name search, geocoding, lead filters (phone, email, no website), raw tags and an HTTP server mode.
- [OpenStreetMap POI Finder - Cafes, Shops, Parks, 1k+ Categories](https://apify.com/scrupulous_waterbird_m4w/osm-poi-finder): "Query OpenStreetMap's Overpass API for any bounding box + tag filter and return points of interest as structured JSON."; pay per platform usage (no per-row event price); 43 total users, 15 monthly users, no ratings, 27.6% runs succeeded; leads with 1,000+ categories, bounding box and tag filters, node/way/relation support and the full raw tag map.
- [OpenStreetMap Scraper - Business & POI Data, No Key](https://apify.com/logiover/openstreetmap-business-poi-scraper): "An OpenStreetMap scraper that extracts local business and points-of-interest (POI) data by category from the live OpenStreetMap database via the free Overpass API."; from $1.50 per 1,000 results ($0.003 per result on Free plus a $0.00005 start event); 28 total users, 0 monthly users, no ratings, 100.0% runs succeeded; leads with 50+ categories, city, bounding box and radius modes, contact fields and quality filters.
- [OpenStreetMap Scraper - POI & Places by City or Radius](https://apify.com/thequietstack/openstreetmap-extract): "OpenStreetMap scraper for local lead generation and market research: places and POIs from the Overpass API as one clean table with name, category, address, coordinates, opening hours and the Contact details OSM holds."; from $1.40 per 1,000 extracted places ($0.002 per place on Free plus a $0.00005 start event); 18 total users, 5 monthly users, no ratings, 94.1% runs succeeded; leads with 34 presets, field completeness report, license and attribution in every row, `maxCostUsd` cap, Overpass fallbacks and a fail-closed busy-server mode.
- [OpenStreetMap Scraper - OSM POI Data, No-Website Leads](https://apify.com/snow_leo_data/openstreetmap-business-scraper): "Find local businesses that have no website - the single easiest pitch in web design, SEO, and digital marketing."; $0.70 per 1,000 leads with no start event; 7 total users, 2 monthly users, no ratings, 100.0% runs succeeded; leads with 59 fields, chain removal before billing, E.164 phone normalization and six website tag checks.
- [n8n template 3827: Generate business leads with OpenStreetMap data and save to Google Sheets](https://n8n.io/workflows/3827): free template, 1,272 views, created 2025-05-01, 15 nodes; leads with a no-paid-API Overpass pipeline that loops and writes business leads to Google Sheets.
- [n8n template 16997: Log nearby businesses from OpenStreetMap to Google Sheets by proximity](https://n8n.io/workflows/16997): free template, 59 views, created 2026-07-11, 8 nodes; leads with a form trigger, Nominatim geocoding, Overpass lookup and normalized Google Sheets rows including website availability.
- [Free workflow: OSM to deduped dental clinic lead list (PT/ES) on a schedule](https://community.n8n.io/t/free-workflow-osm-to-deduped-dental-clinic-lead-list-pt-es-on-a-schedule/312791): free n8n community workflow, 6 nodes; leads with a daily scheduled Overpass query for `amenity=dentist`, normalization, named-entry filter, in-run dedupe by lowercase name and a JSON file output, with "no paid APIs".

## Applied

- Title: `OpenStreetMap POI Lead Finder with n8n, Slack, Google Sheets and CSV`
- Repository: `benthepythondev00/osm-poi-intelligence-n8n-workflow` with tag `v1.0.0` so the GitHub Action is usable as `uses: benthepythondev00/osm-poi-intelligence-n8n-workflow@v1.0.0`
- Headline: Importable n8n workflow and GitHub Action that run the OpenStreetMap POI Scraper Apify Actor, apply keyword and contact lead filters, skip OSM elements delivered in the last 30 days, add the openstreetmap.org element link and ODbL attribution, and deliver a Slack digest with optional Google Sheets rows, JSON and CSV files.
- Description: Leads with the concrete output (40 normalized fields including `osm_url`, `has_phone`, `has_website`, `has_email`, `is_chain`, `contact_score`, `license` and `attribution`), both delivery paths (n8n and GitHub Action), 30-day `osm_type:osm_id` dedupe, phone, email, no-website and keyword filters, the 19 Actor presets plus `customTag`, dated Apify cost facts and the live 5-row run from 17 December 2026. The FAQ answers setup, filters, dedupe, cost, credentials, license and empty runs.
- Why: The five OpenStreetMap Actors in the Store offer category coverage, geocoding and lead filters but none ships an n8n workflow, GitHub Action, cross-run state or Slack plus Sheets delivery. The three free n8n workflows call Overpass directly and cover a single use case (Sheets loop, form lookup, dental JSON file) with no cross-run dedupe by OSM id and no GitHub Action. No 2026 listing combines the maintained Actor, both automation packages, 30-day dedupe and multi-channel delivery while keeping the ODbL license fields in every row.

## Feature baseline

- Scheduled execution: baseline (6 of 8 rivals: 5 Apify Actors run on Apify schedules and community workflow 312791 ships a daily schedule; templates 3827 and 16997 ship manual and form triggers only); ours: yes, tested by `test_workflow_shape` and the Action cron example in README
- Structured POI fields (name, address, phone, website, coordinates): baseline (8 of 8 rivals); ours: yes, tested by `test_runner_parse_and_filters` and `test_code_node_harness`
- Category presets plus custom OSM tag filter: baseline (8 of 8 rivals; the Actors expose presets or tag queries and the three n8n workflows query OSM tags directly); ours: yes, 19 presets plus `customTag`, tested by `test_runner_build_input_and_validation` and `test_http_node_maps_inputs_to_actor`
- Contact lead filters (phone, email, website or no website): baseline (3 of 8 rivals: automation-lab, thequietstack and snow_leo_data); ours: yes, tested by `test_runner_parse_and_filters` and `test_code_node_harness`
- Keyword filter on name, brand, cuisine or category: differentiator (0 of 8 rivals document a post-fetch keyword filter; automation-lab searches by place or brand name inside its Overpass query); ours: yes, tested by `test_runner_parse_and_filters` and `test_code_node_harness`
- Cross-run dedupe by stable OSM element id: differentiator (0 of 8 rivals keep cross-run state keyed by OSM id; community workflow 312791 dedupes by lowercase name within one run and thequietstack prevents duplicate rows within a run); ours: yes, 30-day TTL, tested by `test_code_node_harness`, `test_runner_apply_seen` and `test_cli_against_mock_apify_endpoint_with_state`
- Slack digest plus Google Sheets rows in one workflow: differentiator (0 of 8 rivals ship both; templates 3827 and 16997 write Sheets only and community workflow 312791 writes JSON); ours: yes, configured in the workflow JSON and digest format tested by `test_code_node_harness` and `test_runner_format_digest_and_scope`
- CSV and JSON output from a GitHub Action or CLI with a state file: differentiator (0 of 8 rivals); ours: yes, tested by `test_runner_write_csv`, `test_cli_against_mock_apify_endpoint_with_state` and `test_action_maps_inputs`
- OSM element URL plus ODbL license and attribution in every row: baseline (4 of 8 rivals: automation-lab, thequietstack, snow_leo_data and logiover link or license rows; none of the three n8n workflows carries an attribution field); ours: yes, added during normalization and checked in `test_code_node_harness`, `test_runner_parse_and_filters` and `test_runner_write_csv`
- City-name or place-name geocoding: differentiator (automation-lab, logiover, thequietstack and n8n template 16997 accept city or place names); ours: missing (the Actor takes latitude and longitude only; README states this and shows the Berlin coordinates)
- Raw OSM tag dump and chain removal: differentiator (scrupulous_waterbird_m4w exposes the raw tag map and snow_leo_data removes chains before billing); ours: partial (rows carry the main OSM tags and `is_chain`, but not the full raw tag map and chain rows are not removed before billing)
- No LLM key or extra scraping vendor key: baseline (8 of 8 rivals); ours: yes, one Apify API token, checked by `test_notes_and_no_embedded_credentials` and `test_docs_and_metadata`

## AI search (GEO/AEO)

- "How do I get OpenStreetMap POI leads into n8n?": answered by the README "Quick start in n8n" steps, the "Watch settings" table and the workflow sticky notes.
- "Is there an n8n workflow for OpenStreetMap business leads with Slack and Google Sheets?": answered by the README title, intro, comparison table and FAQ "Is there an n8n workflow for OpenStreetMap business leads with Slack and Google Sheets?".
- "How do I find businesses without a website on OpenStreetMap?": answered by the README "Watch settings" row for `noWebsiteOnly` and FAQ "How do I find businesses without a website on OpenStreetMap?".
- "Can I dedupe OpenStreetMap results across scheduled n8n runs?": answered by the README "Dedupe, filters and billing" section and FAQ "Why did my run return no rows?".
- "Can I run the OpenStreetMap POI Scraper from GitHub Actions?": answered by the README "GitHub Action" section and `action.yml`.
- "How much does the OpenStreetMap POI Scraper cost per run?": answered by the README "Cost" section with dated Free plan prices and the Actor page link.
- "What license applies to OpenStreetMap data?": answered by the README "Data source, license and attribution" section and `llms.txt`.

## Rank after live

(day 7 and day 30 reads are appended here by the engine)
