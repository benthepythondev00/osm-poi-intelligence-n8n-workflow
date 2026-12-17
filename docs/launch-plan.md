# Launch week: OpenStreetMap POI Lead Finder with n8n, Slack, Google Sheets and CSV (github)

Date: 2026-12-17

## Day 1

- Engine job publishes `benthepythondev00/osm-poi-intelligence-n8n-workflow`, pushes the verified bundle, creates the `v1.0.0` release for the GitHub Action, reads back the raw README, workflow JSON, `action.yml`, runner and examples, and records the asset through `ecosystem_dist.record_asset` and `organic.record_route`.
- Engine job adds repository topics for `n8n`, `n8n-workflow`, `openstreetmap`, `osm`, `overpass`, `poi`, `local-business`, `lead-generation`, `apify`, `github-actions` and `workflow-automation`.

## Day 2-3

- Engine job reads GitHub repository traffic (views, clones), stars, forks and release downloads for `osm-poi-intelligence-n8n-workflow`.
- Draft for Ben only: one short factual reply in the n8n community thread "Free workflow: OSM to deduped dental clinic lead list (PT/ES) on a schedule" or a related Overpass question, disclosing authorship and linking the repository where someone asks for dedupe across scheduled runs or Slack and Sheets delivery. No unsolicited posts and no n8n template submission, since Ben skipped n8n template submissions on 2026-10-06.
- Engine job watches Apify Actor runs for `osm-poi-intelligence` and refreshes the real-run example and README run date after later successful runs.

## Day 4-7

- Engine job compares the Apify Actor run count for `osm-poi-intelligence` with the day 1 baseline (358 total runs, 9 total users, 0 monthly users, 28 successful runs in the last 30 days, 0 reviews, last run 2026-12-17T17:21:06Z) to check for referral runs.
- Engine job refreshes `data/actor.json` if Apify pricing or metadata drifts, and checks the OpenStreetMap copyright and Overpass usage policy pages for changes.
- Engine job answers any GitHub issue with setup problems and fixes the workflow JSON, runner or CSV output if a real import error is reported.

## Measure

- GitHub repository views: at least 50 by day 7
- GitHub clones and release downloads: at least 10 by day 7
- New Apify runs for `osm-poi-intelligence`: at least 1 attributable to the repository by day 7
- Workflow import or CLI failures reported: 0 unresolved by day 7
