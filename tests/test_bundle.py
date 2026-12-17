#!/usr/bin/env python3
"""Offline tests for the n8n workflow, GitHub Action runner and published bundle."""
from __future__ import annotations

import csv
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKFLOW_PATH = ROOT / "workflows" / "osm-poi-leads.json"
ACTOR_URL = "https://apify.com/benthepythondev/osm-poi-intelligence"
RUNNER_PATH = ROOT / "scripts" / "run_osm_pois.py"


def load_runner():
    spec = importlib.util.spec_from_file_location("run_osm_pois", RUNNER_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class WorkflowBundleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = json.loads(WORKFLOW_PATH.read_text(encoding="utf-8"))
        cls.nodes = {node["name"]: node for node in cls.workflow["nodes"]}
        cls.runner = load_runner()
        cls.raw_rows = json.loads((ROOT / "examples" / "raw-run.json").read_text(encoding="utf-8"))

    def test_workflow_shape(self):
        self.assertEqual(
            self.workflow["name"],
            "Send daily OpenStreetMap POI leads digest to Slack and Sheets",
        )
        self.assertFalse(self.workflow["active"])
        self.assertEqual(self.workflow["settings"]["executionOrder"], "v1")
        expected = {
            "Daily schedule",
            "Set watch settings",
            "Run OpenStreetMap POI Scraper",
            "Filter new POIs and build digest",
            "Send Slack digest",
            "Split POI rows",
            "Append to Google Sheets",
        }
        self.assertTrue(expected.issubset(self.nodes))
        self.assertEqual(
            self.workflow["connections"]["Daily schedule"]["main"][0][0]["node"],
            "Set watch settings",
        )
        self.assertEqual(
            self.workflow["connections"]["Set watch settings"]["main"][0][0]["node"],
            "Run OpenStreetMap POI Scraper",
        )
        self.assertEqual(
            self.workflow["connections"]["Run OpenStreetMap POI Scraper"]["main"][0][0]["node"],
            "Filter new POIs and build digest",
        )
        targets = [
            row["node"]
            for row in self.workflow["connections"]["Filter new POIs and build digest"]["main"][0]
        ]
        self.assertEqual(targets, ["Send Slack digest", "Split POI rows"])
        self.assertEqual(
            self.workflow["connections"]["Split POI rows"]["main"][0][0]["node"],
            "Append to Google Sheets",
        )

    def test_notes_and_no_embedded_credentials(self):
        notes = [node for node in self.workflow["nodes"] if node["type"] == "n8n-nodes-base.stickyNote"]
        self.assertGreaterEqual(len(notes), 4)
        all_text = json.dumps(self.workflow)
        self.assertIn(ACTOR_URL, all_text)
        self.assertNotIn('"credentials"', all_text)
        self.assertNotIn("apify_api_", all_text)
        self.assertIn("Authorization: Bearer YOUR_APIFY_TOKEN", all_text)
        self.assertIn("OpenStreetMap contributors", all_text)
        for node in self.workflow["nodes"]:
            self.assertIn("position", node)
            self.assertIn("typeVersion", node)

    def test_set_node_matches_actor_inputs(self):
        assignments = {
            row["name"]: row
            for row in self.nodes["Set watch settings"]["parameters"]["assignments"]["assignments"]
        }
        expected = {
            "poiType": "string",
            "latitude": "number",
            "longitude": "number",
            "radius": "number",
            "customTag": "string",
            "maxResults": "number",
            "keywords": "string",
            "requirePhone": "boolean",
            "requireEmail": "boolean",
            "noWebsiteOnly": "boolean",
            "onlyNew": "boolean",
            "slackWebhookUrl": "string",
        }
        for name, value_type in expected.items():
            self.assertIn(name, assignments)
            self.assertEqual(assignments[name]["type"], value_type)
        self.assertEqual(assignments["poiType"]["value"], "restaurants")
        self.assertEqual(assignments["latitude"]["value"], 52.52)
        self.assertEqual(assignments["longitude"]["value"], 13.405)
        self.assertEqual(assignments["radius"]["value"], 1000)
        self.assertEqual(assignments["maxResults"]["value"], 50)

    def test_http_node_maps_inputs_to_actor(self):
        params = self.nodes["Run OpenStreetMap POI Scraper"]["parameters"]
        self.assertEqual(
            params["url"],
            "https://api.apify.com/v2/acts/benthepythondev~osm-poi-intelligence/run-sync-get-dataset-items",
        )
        self.assertEqual(params["method"], "POST")
        self.assertEqual(params["authentication"], "genericCredentialType")
        self.assertEqual(params["genericAuthType"], "httpHeaderAuth")
        body = params["body"]
        self.assertTrue(body.startswith("={{ JSON.stringify("))
        for field in ("poiType", "latitude", "longitude", "radius", "maxResults", "customTag"):
            self.assertIn(field, body)
        self.assertEqual(params["options"]["timeout"], 300000)

    def test_code_node_harness(self):
        proc = subprocess.run(
            ["node", str(ROOT / "tests" / "workflow_code_harness.mjs")],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
        self.assertIn("all checks passed", proc.stdout)

    def test_runner_build_input_and_validation(self):
        self.assertEqual(
            self.runner.build_input(
                poi_type="cafes",
                latitude=48.1372,
                longitude=11.5756,
                radius=800,
                max_results=25,
            ),
            {
                "poiType": "cafes",
                "latitude": 48.1372,
                "longitude": 11.5756,
                "radius": 800,
                "maxResults": 25,
            },
        )
        self.assertEqual(
            self.runner.build_input(poi_type="shops", custom_tag='"shop"="bakery"'),
            {
                "poiType": "shops",
                "latitude": 52.52,
                "longitude": 13.405,
                "radius": 1000,
                "maxResults": 50,
                "customTag": '"shop"="bakery"',
            },
        )
        self.assertNotIn("customTag", self.runner.build_input(custom_tag="  "))
        self.runner.validate_input(poi_type="restaurants", latitude=-90, longitude=180, radius=100, max_results=2000)
        for bad in (
            {"poi_type": "", "latitude": 52.52, "longitude": 13.405},
            {"poi_type": "x" * 65, "latitude": 52.52, "longitude": 13.405},
            {"poi_type": "restaurants", "latitude": 91, "longitude": 13.405},
            {"poi_type": "restaurants", "latitude": "abc", "longitude": 13.405},
            {"poi_type": "restaurants", "latitude": 52.52, "longitude": -181},
            {"poi_type": "restaurants", "latitude": 52.52, "longitude": 13.405, "radius": 99},
            {"poi_type": "restaurants", "latitude": 52.52, "longitude": 13.405, "radius": 50001},
            {"poi_type": "restaurants", "latitude": 52.52, "longitude": 13.405, "max_results": 0},
            {"poi_type": "restaurants", "latitude": 52.52, "longitude": 13.405, "max_results": 2001},
            {"poi_type": "restaurants", "latitude": 52.52, "longitude": 13.405, "custom_tag": "[amenity=restaurant]"},
            {"poi_type": "restaurants", "latitude": 52.52, "longitude": 13.405, "custom_tag": "a\nb"},
            {"poi_type": "restaurants", "latitude": True, "longitude": 13.405},
        ):
            with self.assertRaises(ValueError):
                self.runner.validate_input(**bad)

    def test_runner_parse_and_filters(self):
        pois = self.runner.parse_pois(self.raw_rows, scraped_at="2026-12-17T17:21:30+00:00")
        self.assertEqual(
            [poi["osm_key"] for poi in pois],
            ["node:89274833", "node:89274703", "node:89274696", "node:89274641", "node:89274854"],
        )
        carambar = pois[0]
        self.assertEqual(carambar["name"], "Carambar")
        self.assertEqual(carambar["osm_id"], 89274833)
        self.assertEqual(carambar["osm_type"], "node")
        self.assertEqual(carambar["osm_url"], "https://www.openstreetmap.org/node/89274833")
        self.assertEqual(carambar["category"], "restaurant")
        self.assertEqual(carambar["full_address"], "1, Rathausstraße, 10178 Berlin, DE")
        self.assertEqual(carambar["website"], "https://carambar.de")
        self.assertFalse(carambar["has_phone"])
        self.assertTrue(carambar["has_website"])
        self.assertFalse(carambar["has_email"])
        self.assertTrue(carambar["has_address"])
        self.assertEqual(carambar["contact_score"], 3)
        self.assertEqual(carambar["license"], "ODbL 1.0")
        self.assertEqual(carambar["attribution"], "© OpenStreetMap contributors")
        self.assertEqual(carambar["source"], "OpenStreetMap via osm-poi-intelligence")
        self.assertEqual(carambar["scraped_at"], "2026-12-17T17:21:30+00:00")
        self.assertEqual(pois[4]["name"], "Matzbach")
        self.assertEqual(pois[4]["full_address"], "")

        no_site = self.runner.parse_pois(self.raw_rows, no_website_only=True)
        self.assertEqual([poi["name"] for poi in no_site], ["Aapka", "Beast Berlin", "Matzbach"])
        self.assertEqual(self.runner.parse_pois(self.raw_rows, require_phone=True), [])
        self.assertEqual(self.runner.parse_pois(self.raw_rows, require_email=True), [])
        indian = self.runner.parse_pois(self.raw_rows, keywords="indian")
        self.assertEqual([poi["name"] for poi in indian], ["Aapka"])
        cuisine = self.runner.parse_pois(self.raw_rows, keywords="indian, steak")
        self.assertEqual([poi["name"] for poi in cuisine], ["Aapka", "Beast Berlin"])

        rich = {
            "osm_id": 123,
            "osm_type": "node",
            "latitude": 52.5,
            "longitude": 13.4,
            "name": "Acme Bistro",
            "amenity": "restaurant",
            "address": {"housenumber": "5", "street": "Main St", "city": "Berlin", "postcode": "10115", "country": "DE"},
            "phone": "+49 30 1234",
            "website": "https://acme.example",
            "email": "hello@acme.example",
            "opening_hours": "Mo-Fr 09:00-18:00",
            "brand": "Acme",
            "operator": "Acme Group",
            "cuisine": "pizza",
        }
        rich_pois = self.runner.parse_pois([rich])
        self.assertEqual(rich_pois[0]["is_chain"], True)
        self.assertEqual(rich_pois[0]["contact_score"], 5)
        self.assertEqual(len(self.runner.parse_pois([rich], require_phone=True, require_email=True)), 1)
        self.assertEqual(self.runner.parse_pois([rich], no_website_only=True), [])

        rows = [
            self.raw_rows[0],
            self.raw_rows[0],
            {"status": "no_results"},
            {**self.raw_rows[0], "osm_id": 999, "name": None},
            {**self.raw_rows[0], "osm_id": 1000, "name": "No Address", "address": None, "opening_hours": None},
        ]
        parsed = self.runner.parse_pois(rows, scraped_at="2026-12-17T00:00:00+00:00")
        self.assertEqual([poi["osm_key"] for poi in parsed], ["node:89274641", "node:1000"])
        self.assertEqual(parsed[1]["full_address"], "")
        self.assertEqual(len(self.runner.parse_pois({"data": [self.raw_rows[0]]})), 1)
        self.assertEqual(len(self.runner.parse_pois(self.raw_rows[0])), 1)
        self.assertEqual(self.runner.parse_pois("not-a-list"), [])
        self.assertEqual(self.runner.parse_pois([]), [])

    def test_runner_apply_seen(self):
        rows = [
            {"osm_key": "node:1"},
            {"osm_key": "node:2"},
        ]
        now_ms = 1_800_000_000_000
        seen = {"stale": now_ms - 40 * 24 * 60 * 60 * 1000, "bad": "not-a-timestamp"}
        fresh = self.runner.apply_seen(rows, seen, now_ms=now_ms)
        self.assertEqual([row["osm_key"] for row in fresh], ["node:1", "node:2"])
        self.assertEqual(seen, {"node:1": now_ms, "node:2": now_ms})
        self.assertEqual(self.runner.apply_seen(rows, seen, now_ms=now_ms), [])
        later = now_ms + 31 * 24 * 60 * 60 * 1000
        self.assertEqual(
            [row["osm_key"] for row in self.runner.apply_seen(rows, seen, now_ms=later)],
            ["node:1", "node:2"],
        )

    def test_runner_format_digest_and_scope(self):
        pois = self.runner.parse_pois(self.raw_rows, scraped_at="2026-12-17T17:21:30+00:00")
        self.assertEqual(len(pois), 5)
        committed = json.loads((ROOT / "examples" / "real-run.json").read_text(encoding="utf-8"))
        self.assertEqual(pois, committed)
        scope = self.runner.build_scope()
        self.assertEqual(scope, "restaurants within 1000 m of 52.52,13.405")
        self.assertEqual(
            self.runner.build_scope(
                "cafes", 48.1372, 11.5756, 800, '"amenity"="cafe"', "coffee, bakery", True, False, True
            ),
            'cafes within 800 m of 48.1372,11.5756 | custom tag: "amenity"="cafe" | keywords: coffee, bakery | filters: must have phone, no website',
        )
        digest = self.runner.format_digest(pois, scope)
        self.assertIn("OpenStreetMap POIs: 5 places (restaurants within 1000 m of 52.52,13.405)", digest)
        self.assertIn(
            "1. Carambar\nrestaurant | 1, Rathausstraße, 10178 Berlin, DE | https://carambar.de | hours Mo-Su,PH 12:00-18:00+\nhttps://www.openstreetmap.org/node/89274833",
            digest,
        )
        self.assertIn("5. Matzbach\nrestaurant\nhttps://www.openstreetmap.org/node/89274854", digest)
        self.assertIn("Data © OpenStreetMap contributors (ODbL 1.0).", digest)
        self.assertIn(f"Powered by {ACTOR_URL}", digest)
        single = self.runner.format_digest([pois[0]], scope)
        self.assertIn("OpenStreetMap POIs: 1 place", single)
        empty = self.runner.format_digest([], scope)
        self.assertIn("OpenStreetMap POIs: 0 places", empty)
        self.assertIn(f"Powered by {ACTOR_URL}", empty)

    def test_runner_write_csv(self):
        pois = self.runner.parse_pois(self.raw_rows, scraped_at="2026-12-17T17:21:30+00:00")
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "sub" / "osm-pois.csv"
            self.runner.write_csv(path, pois)
            with path.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[0]["name"], "Carambar")
        self.assertEqual(rows[0]["osm_url"], "https://www.openstreetmap.org/node/89274833")
        self.assertEqual(rows[0]["license"], "ODbL 1.0")
        self.assertEqual(rows[0]["attribution"], "© OpenStreetMap contributors")
        self.assertEqual(rows[0]["has_website"], "True")
        self.assertEqual(rows[0]["contact_score"], "3")
        self.assertEqual(rows[4]["name"], "Matzbach")
        self.assertEqual(rows[4]["phone"], "")

    def test_cli_dry_run(self):
        proc = subprocess.run(
            [
                sys.executable,
                str(RUNNER_PATH),
                "--dry-run",
                "--poi-type", "cafes",
                "--latitude", "48.1372",
                "--longitude", "11.5756",
                "--radius", "800",
                "--max-results", "25",
                "--custom-tag", '"amenity"="cafe"',
                "--keywords", "coffee, bakery",
                "--require-phone",
                "--no-website-only",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(
            data["input"],
            {
                "poiType": "cafes",
                "latitude": 48.1372,
                "longitude": 11.5756,
                "radius": 800,
                "maxResults": 25,
                "customTag": '"amenity"="cafe"',
            },
        )
        self.assertEqual(
            data["filters"],
            {
                "keywords": ["coffee", "bakery"],
                "requirePhone": True,
                "requireEmail": False,
                "noWebsiteOnly": True,
            },
        )
        invalid = subprocess.run(
            [sys.executable, str(RUNNER_PATH), "--dry-run", "--max-results", "0"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("Invalid input", invalid.stderr)

    def _serve(self, handler_cls):
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        return server

    def test_cli_against_mock_apify_endpoint_with_state(self):
        captured = {}
        rows = self.raw_rows

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                captured["path"] = self.path
                captured["auth"] = self.headers.get("Authorization")
                captured["probe"] = self.headers.get("X-IE-Probe")
                captured["body"] = json.loads(self.rfile.read(length).decode("utf-8"))
                payload = json.dumps(rows).encode("utf-8")
                self.send_response(201)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        server = self._serve(Handler)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = pathlib.Path(tmp)
                out_path = tmp_path / "osm-pois.json"
                csv_path = tmp_path / "osm-pois.csv"
                state_path = tmp_path / "state.json"
                gh_path = tmp_path / "github-output.txt"
                env = {k: v for k, v in os.environ.items() if k != "APIFY_TOKEN"}
                args = [
                    sys.executable,
                    str(RUNNER_PATH),
                    "--token", "test-token",
                    "--endpoint", f"http://127.0.0.1:{server.server_port}/run-sync-get-dataset-items",
                    "--poi-type", "restaurants",
                    "--latitude", "52.52",
                    "--longitude", "13.405",
                    "--radius", "1000",
                    "--max-results", "5",
                    "--keywords", "carambar",
                    "--state-file", str(state_path),
                    "--output", str(out_path),
                    "--csv", str(csv_path),
                    "--probe",
                ]
                proc = subprocess.run(
                    args + ["--github-output", str(gh_path)],
                    cwd=ROOT,
                    text=True,
                    capture_output=True,
                    timeout=60,
                    env=env,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(captured["auth"], "Bearer test-token")
                self.assertEqual(captured["probe"], "1")
                self.assertIn("timeout=300", captured["path"])
                self.assertEqual(
                    captured["body"],
                    {
                        "poiType": "restaurants",
                        "latitude": 52.52,
                        "longitude": 13.405,
                        "radius": 1000,
                        "maxResults": 5,
                    },
                )
                written = json.loads(out_path.read_text(encoding="utf-8"))
                self.assertEqual(len(written), 1)
                self.assertEqual(written[0]["name"], "Carambar")
                with csv_path.open(encoding="utf-8", newline="") as handle:
                    csv_rows = list(csv.DictReader(handle))
                self.assertEqual(len(csv_rows), 1)
                self.assertEqual(csv_rows[0]["osm_key"], "node:89274833")
                state = json.loads(state_path.read_text(encoding="utf-8"))
                self.assertIn("node:89274833", state["seen"])
                self.assertNotIn("node:89274703", state["seen"])
                gh_text = gh_path.read_text(encoding="utf-8")
                self.assertIn("count=1", gh_text)
                self.assertIn("output_path=", gh_text)
                self.assertIn("csv_path=", gh_text)
                self.assertIn("OSM_EOF", gh_text)

                second_out = tmp_path / "osm-pois-2.json"
                second_args = list(args)
                idx = second_args.index(str(out_path))
                second_args[idx] = str(second_out)
                proc = subprocess.run(
                    second_args,
                    cwd=ROOT,
                    text=True,
                    capture_output=True,
                    timeout=60,
                    env=env,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(json.loads(second_out.read_text(encoding="utf-8")), [])

                third_out = tmp_path / "osm-pois-3.json"
                third_args = [arg for arg in second_args if arg not in ("--state-file", str(state_path))]
                idx = third_args.index(str(second_out))
                third_args[idx] = str(third_out)
                proc = subprocess.run(
                    third_args,
                    cwd=ROOT,
                    text=True,
                    capture_output=True,
                    timeout=60,
                    env=env,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(len(json.loads(third_out.read_text(encoding="utf-8"))), 1)
        finally:
            server.shutdown()
            server.server_close()

    def test_cli_reports_http_failure(self):
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                payload = b'{"error":{"message":"actor failed"}}'
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        server = self._serve(Handler)
        try:
            proc = subprocess.run(
                [
                    sys.executable,
                    str(RUNNER_PATH),
                    "--token", "test-token",
                    "--endpoint", f"http://127.0.0.1:{server.server_port}/run-sync-get-dataset-items",
                ],
                cwd=ROOT,
                text=True,
                capture_output=True,
                timeout=60,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("HTTP 500", proc.stderr)
        finally:
            server.shutdown()
            server.server_close()

    def test_committed_real_run_and_snapshot(self):
        raw = json.loads((ROOT / "examples" / "raw-run.json").read_text(encoding="utf-8"))
        self.assertEqual(len(raw), 5)
        self.assertEqual(
            [row["name"] for row in raw],
            ["Beast Berlin", "Aapka", "Der Alte Fritz", "Carambar", "Matzbach"],
        )
        rows = json.loads((ROOT / "examples" / "real-run.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 5)
        required = {
            "osm_key", "osm_id", "osm_type", "osm_url", "name", "category",
            "latitude", "longitude", "street", "city", "full_address", "phone", "website", "email",
            "opening_hours", "license", "attribution", "source", "scraped_at",
        }
        for row in rows:
            self.assertTrue(required.issubset(row), required - set(row))
            self.assertNotEqual(row.get("status"), "no_results")
            self.assertEqual(row["license"], "ODbL 1.0")
            self.assertEqual(row["attribution"], "© OpenStreetMap contributors")
            self.assertTrue(row["osm_url"].startswith("https://www.openstreetmap.org/"))
        input_data = json.loads((ROOT / "examples" / "input-real-run.json").read_text(encoding="utf-8"))
        self.assertEqual(
            input_data,
            {
                "poiType": "restaurants",
                "latitude": 52.52,
                "longitude": 13.405,
                "radius": 1000,
                "maxResults": 5,
            },
        )
        snapshot = json.loads((ROOT / "data" / "actor.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"], "benthepythondev/osm-poi-intelligence")
        self.assertEqual(snapshot["actor_id"], "0EMD2AVegd3cWZtFz")
        self.assertEqual(snapshot["store_url"], ACTOR_URL)
        prices = {event["event"]: event for event in snapshot["pricing_events"]}
        self.assertIn("apify-default-dataset-item", prices)
        self.assertEqual(prices["apify-default-dataset-item"]["price_usd"], 0.005)
        self.assertEqual(prices["apify-default-dataset-item"]["tiers_usd"]["GOLD"], 0.004)
        self.assertEqual(prices["apify-actor-start"]["price_usd"], 5e-05)

    def test_action_maps_inputs(self):
        action = (ROOT / "action.yml").read_text(encoding="utf-8")
        for needle in (
            "using: composite",
            "apify_token",
            "poi_type",
            "custom_tag",
            "no_website_only",
            "only_new",
            "state_file",
            "output_path",
            "csv_path",
            "github.action_path",
            "OSM_POI_TYPE",
            "--require-phone",
            "--require-email",
            "--no-website-only",
            "--csv",
        ):
            self.assertIn(needle, action)

    def test_docs_and_metadata(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("n8n", readme)
        self.assertIn(ACTOR_URL, readme)
        self.assertIn("Import from File", readme)
        self.assertIn("Authorization: Bearer", readme)
        self.assertIn("GitHub Action", readme)
        self.assertIn("OpenStreetMap contributors", readme)
        self.assertIn("ODbL", readme)
        self.assertIn("FAQ", readme)
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("n8n", llms)
        self.assertIn(ACTOR_URL, llms)
        self.assertIn("ODbL", llms)
        listing = (ROOT / "docs" / "listing-research.md").read_text(encoding="utf-8")
        for heading in (
            "# Listing research:",
            "## Search terms",
            "## Rivals",
            "## Applied",
            "## Feature baseline",
            "## AI search (GEO/AEO)",
        ):
            self.assertIn(heading, listing)
        launch = (ROOT / "docs" / "launch-plan.md").read_text(encoding="utf-8")
        for heading in ("# Launch week:", "## Day 1", "## Day 2-3", "## Day 4-7", "## Measure"):
            self.assertIn(heading, launch)

    def test_no_prohibited_links_or_dashes(self):
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts or "tests" in path.parts:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for bad in (
                "github.io",
                "stripe.com",
                "gumroad.com",
                "rapidapi.com",
                "paypal.com",
                "lemonsqueezy",
                "apify_api_",
                "listingrail",
            ):
                self.assertNotIn(bad, text.lower(), f"{bad} in {path.relative_to(ROOT)}")
            if path.suffix != ".json":
                self.assertNotIn("\u2014", text, f"em dash in {path.relative_to(ROOT)}")
                self.assertNotIn("\u2013", text, f"en dash in {path.relative_to(ROOT)}")


if __name__ == "__main__":
    unittest.main()
