import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const workflow = JSON.parse(
  fs.readFileSync(path.join(root, 'workflows', 'osm-poi-leads.json'), 'utf8')
);
const node = workflow.nodes.find((item) => item.name === 'Filter new POIs and build digest');
assert.ok(node, 'workflow must contain the Code node');
const code = node.parameters.jsCode;
const rawRows = JSON.parse(fs.readFileSync(path.join(root, 'examples', 'raw-run.json'), 'utf8'));
assert.equal(rawRows.length, 5);

const settings = {
  poiType: 'restaurants',
  latitude: 52.52,
  longitude: 13.405,
  radius: 1000,
  customTag: '',
  maxResults: 5,
  keywords: '',
  requirePhone: false,
  requireEmail: false,
  noWebsiteOnly: false,
  onlyNew: true,
  slackWebhookUrl: 'https://hooks.slack.com/services/REPLACE/WITH/YOUR/WEBHOOK',
};

function runCode(input, staticData, config = settings) {
  const $input = { all: () => input.map((json) => ({ json })) };
  const $getWorkflowStaticData = (scope) => {
    assert.equal(scope, 'global');
    return staticData;
  };
  const $ = (name) => {
    assert.equal(name, 'Set watch settings');
    return { first: () => ({ json: config }) };
  };
  const fn = new Function('$input', '$getWorkflowStaticData', '$', code);
  return fn($input, $getWorkflowStaticData, $);
}

const state = {};
let out = runCode(rawRows, state);
assert.equal(out.length, 1);
assert.equal(out[0].json.pois.length, 5);
assert.equal(
  out[0].json.subject,
  'OpenStreetMap POIs: 5 places (restaurants within 1000 m of 52.52,13.405)'
);
assert.deepEqual(
  out[0].json.pois.map((poi) => poi.osm_key),
  ['node:89274833', 'node:89274703', 'node:89274696', 'node:89274641', 'node:89274854']
);
const first = out[0].json.pois[0];
assert.equal(first.name, 'Carambar');
assert.equal(first.osm_id, 89274833);
assert.equal(first.osm_type, 'node');
assert.equal(first.osm_url, 'https://www.openstreetmap.org/node/89274833');
assert.equal(first.category, 'restaurant');
assert.equal(first.full_address, '1, Rathausstraße, 10178 Berlin, DE');
assert.equal(first.city, 'Berlin');
assert.equal(first.postcode, '10178');
assert.equal(first.country, 'DE');
assert.equal(first.phone, '');
assert.equal(first.has_phone, false);
assert.equal(first.website, 'https://carambar.de');
assert.equal(first.has_website, true);
assert.equal(first.email, '');
assert.equal(first.has_email, false);
assert.equal(first.opening_hours, 'Mo-Su,PH 12:00-18:00+');
assert.equal(first.has_address, true);
assert.equal(first.is_chain, false);
assert.equal(first.contact_score, 3);
assert.equal(first.license, 'ODbL 1.0');
assert.equal(first.attribution, '© OpenStreetMap contributors');
assert.equal(first.source, 'OpenStreetMap via osm-poi-intelligence');
assert.ok(!Number.isNaN(Date.parse(first.scraped_at)));
assert.equal(out[0].json.slackWebhookUrl, settings.slackWebhookUrl);
assert.ok(out[0].json.digest.includes('OpenStreetMap POIs: 5 places'));
assert.ok(out[0].json.digest.includes('1. Carambar\nrestaurant | 1, Rathausstraße, 10178 Berlin, DE | https://carambar.de | hours Mo-Su,PH 12:00-18:00+\nhttps://www.openstreetmap.org/node/89274833'));
assert.ok(out[0].json.digest.includes('Data © OpenStreetMap contributors (ODbL 1.0).'));
assert.ok(out[0].json.digest.includes('Powered by https://apify.com/benthepythondev/osm-poi-intelligence'));
assert.ok(state.osmSeen['node:89274833'] > Date.now() - 60 * 1000);

assert.deepEqual(runCode(rawRows, state), []);

out = runCode(rawRows, {}, { ...settings, noWebsiteOnly: true });
assert.deepEqual(
  out[0].json.pois.map((poi) => poi.name),
  ['Aapka', 'Beast Berlin', 'Matzbach']
);
assert.equal(out[0].json.subject.includes('filters: no website'), true);
assert.deepEqual(runCode(rawRows, {}, { ...settings, requirePhone: true }), []);
assert.deepEqual(runCode(rawRows, {}, { ...settings, requireEmail: true }), []);

out = runCode(rawRows, {}, { ...settings, keywords: 'indian' });
assert.equal(out[0].json.pois.length, 1);
assert.equal(out[0].json.pois[0].name, 'Aapka');
assert.ok(out[0].json.subject.includes('keywords: indian'));

out = runCode(rawRows, {}, { ...settings, keywords: 'indian, steak' });
assert.equal(out[0].json.pois.length, 2);
assert.deepEqual(
  out[0].json.pois.map((poi) => poi.name),
  ['Aapka', 'Beast Berlin']
);

const rich = {
  osm_id: 123,
  osm_type: 'node',
  latitude: 52.5,
  longitude: 13.4,
  name: 'Acme Bistro',
  amenity: 'restaurant',
  address: { housenumber: '5', street: 'Main St', city: 'Berlin', postcode: '10115', country: 'DE' },
  phone: '+49 30 1234',
  website: 'https://acme.example',
  email: 'hello@acme.example',
  opening_hours: 'Mo-Fr 09:00-18:00',
  brand: 'Acme',
  operator: 'Acme Group',
  cuisine: 'pizza',
};
out = runCode([rich], {});
assert.equal(out[0].json.pois[0].is_chain, true);
assert.equal(out[0].json.pois[0].has_phone, true);
assert.equal(out[0].json.pois[0].has_email, true);
assert.equal(out[0].json.pois[0].contact_score, 5);
assert.ok(out[0].json.digest.includes('phone +49 30 1234 | email hello@acme.example | https://acme.example'));
out = runCode([rich], {}, { ...settings, requirePhone: true, requireEmail: true });
assert.equal(out[0].json.pois.length, 1);
assert.equal(runCode([rich], {}, { ...settings, noWebsiteOnly: true }).length, 0);

assert.deepEqual(runCode([{ status: 'no_results' }], {}), []);
assert.deepEqual(runCode([], {}), []);
assert.deepEqual(runCode([{ ...rawRows[0], name: null }], {}), []);
assert.deepEqual(runCode([{ ...rawRows[0], osm_id: null }], {}), []);
assert.equal(runCode([rawRows[0], rawRows[0]], {}).length, 1);
assert.equal(runCode([[rawRows[0]]], {}).length, 1);

out = runCode([rawRows[0]], {}, { ...settings, onlyNew: false });
assert.equal(out[0].json.pois.length, 1);
out = runCode([rawRows[0]], state, { ...settings, onlyNew: false });
assert.equal(out[0].json.pois.length, 1);

const oldState = {
  osmSeen: {
    'node:89274833': Date.now() - 31 * 24 * 60 * 60 * 1000,
    'node:999': Date.now() - 5 * 24 * 60 * 60 * 1000,
    stale: Date.now() - 40 * 24 * 60 * 60 * 1000,
    bad: 'not-a-timestamp',
  },
};
out = runCode(rawRows, oldState);
assert.deepEqual(
  out[0].json.pois.map((poi) => poi.name),
  ['Aapka', 'Der Alte Fritz', 'Beast Berlin', 'Matzbach', 'Carambar'].sort((a, b) => {
    const score = { Matzbach: 0, Aapka: 2, 'Beast Berlin': 2, 'Der Alte Fritz': 3, Carambar: 3 };
    return score[b] - score[a] || a.localeCompare(b);
  })
);
assert.ok(!('stale' in oldState.osmSeen));
assert.ok(!('bad' in oldState.osmSeen));
assert.ok('node:999' in oldState.osmSeen);
assert.ok(oldState.osmSeen['node:89274833'] > Date.now() - 60 * 1000);

out = runCode([rich], {}, { ...settings, customTag: '"amenity"="restaurant"' });
assert.equal(
  out[0].json.subject,
  'OpenStreetMap POIs: 1 place (restaurants within 1000 m of 52.52,13.405 | custom tag: "amenity"="restaurant")'
);

console.log('workflow code harness: all checks passed');
