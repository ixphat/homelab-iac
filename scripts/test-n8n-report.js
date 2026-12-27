#!/usr/bin/env node
// ADR-015: runs the rendered "Report" field with saved answers. First roles/n8n/tests/render.yml, then: node scripts/test-n8n-report.js [--show]
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const samples = path.join(import.meta.dirname, '../ansible/roles/n8n/tests/samples');
const read = (name) => fs.readFileSync(path.join(samples, name), 'utf8');
const flow = JSON.parse(fs.readFileSync((process.env.N8N_RENDER ?? '/tmp/n8n-render') + '/workflow.json', 'utf8'));
const field = (name) => flow.nodes.find((node) => node.name === name).parameters.jsonOutput;
const run = new Function('$', '$now', '$execution', 'return ' + field('Report').slice(3, -2));
const real = JSON.parse(field('Settings'));

const HOUR = 3600;
const NOW = Date.parse('2027-01-05T09:00:00+07:00') / 1000;
const ok = (body) => ({ statusCode: 200, body });
const REFUSED = { error: { message: 'connect ECONNREFUSED' } }; // what onError=continueRegularOutput hands on

// Two known checks: one daily, one weekly
const two = { ...real, checks: { 'guest-backups': real.checks['guest-backups'], 'software-drift': real.checks['software-drift'] } };
const ROADMAP = JSON.parse(read('roadmap.json'));
const OVERDUE = 'due 2027-01-04 | B-02: ';
const base = () => ({
  settings: structuredClone(two),
  metrics: ok(JSON.parse(read('prometheus.json'))),
  runs: ok(JSON.parse(read('ci-run.json'))),
  jobs: ok(JSON.parse(read('ci-jobs.json'))),
  roadmap: { statusCode: 200, data: ROADMAP.filter((line) => !line.includes(OVERDUE)).join('\n') },
  now: NOW,
  mode: 'production',
});
const set = (input, check, m, value) => {
  const list = input.metrics.body.data.result;
  const at = list.findIndex((series) => (series.metric.check ?? '') === check && series.metric.m === m);
  if (at >= 0) list.splice(at, 1);
  if (value !== undefined) list.push({ metric: { ...(check ? { check } : {}), m }, value: [NOW, String(value)] });
};
const age = (input, check, hours) => {
  set(input, check, 'last', NOW - hours * HOUR);
  set(input, check, 'worst', hours * HOUR);
};
const job = (input, name) => input.jobs.body.jobs.find((entry) => entry.name === name);

const report = (input) => {
  const nodes = { Settings: input.settings, Checks: input.metrics, 'CI run': input.runs, 'CI jobs': input.jobs, 'Due dates': input.roadmap };
  const out = run((name) => ({ first: () => ({ json: nodes[name] }) }), { toMillis: () => input.now * 1000 }, { mode: input.mode });
  assert.ok(out.embed.description.length <= 4096, 'description ' + out.embed.description.length);
  assert.ok(out.embed.title.length <= 256);
  assert.ok(out.embed.title.length + out.embed.description.length <= 6000);
  for (const line of out.file.split('\n').filter((entry) => /^\| (failed|no data) \|/.test(entry))) {
    assert.equal(line.match(/\]\(https:\/\/[^)\s]+\)/g)?.length, 1, 'one link: ' + line);
  }
  const lines = out.embed.description.split('\n\n**Due soon**')[0].split('\n');
  lines.forEach((line, at) => {
    if (!/^(❌|⚠️) \*\*/.test(line)) return;
    assert.equal((line + (lines[at + 1] ?? '').replace(/^(❌|⚠️|⏸️|…|✅).*/, '')).match(/\]\(https:\/\/[^)\s]+\)/g)?.length, 1, 'one link in Discord: ' + line);
  });
  const total = Object.values(out.counts).reduce((sum, value) => sum + value, 0);
  assert.equal(out.file.split('\n').filter((line) => /^\| (failed|no data|off on purpose|passed) \|/.test(line)).length, total, 'every row is in the file');
  return out;
};
const rowOf = (out, name) => {
  const line = out.file.split('\n').find((entry) => entry.split(' | ')[1] === name);
  assert.ok(line, 'no row ' + name);
  return line.split(' | ')[0].slice(2);
};
const BACKUPS = 'Backups';
const DRIFT = 'Installed software';
const SCAN = 'Vulnerability scan';

const cases = {
  'all passed: one line, no rows'() {
    const out = report(base());
    assert.deepEqual(out.counts, { failed: 0, nodata: 0, off: 0, passed: 7 });
    assert.match(out.embed.description, /^❌ 0 failed · ⚠️ 0 no data · ✅ 7 passed\n\n✅ 7 passed: Backups, /);
    assert.ok(!out.embed.description.includes('· CIS'));
    assert.equal(out.embed.title, 'Weekly control report · Tue 5 Jan 2027'.replace(' 2027', ''));
    assert.equal(out.ping, '');
    assert.equal(out.name, 'report-2027-01-05.md');
  },
  'failed: a full row with its numbers'() {
    const input = base();
    set(input, 'guest-backups', 'now', 0);
    const out = report(input);
    assert.equal(rowOf(out, BACKUPS), 'failed');
    assert.match(out.embed.description, /❌ \*\*Backups\*\* · CIS 11\.2 · NIST [A-Z]{2}\.[A-Z]{2}-\d\d.* · ISO \d\.\d+/);
    assert.match(out.embed.description, /Last result: failed, Tue 5 Jan\./);
    assert.ok(!/passed: .*Backups/.test(out.embed.description));
  },
  'daily check (26 h): 25 h is fresh, 27 h is too old'() {
    const input = base();
    age(input, 'guest-backups', 25);
    assert.equal(rowOf(report(input), BACKUPS), 'passed');
    age(input, 'guest-backups', 27);
    const out = report(input);
    assert.equal(rowOf(out, BACKUPS), 'no data');
    assert.match(out.embed.description, /No fresh result: the last one is from Mon 4 Jan, the limit is 26 h\./);
  },
  'weekly check (170 h): 27 h and 169 h are fresh, 171 h is too old'() {
    const input = base();
    for (const hours of [27, 169]) {
      age(input, 'software-drift', hours);
      assert.equal(rowOf(report(input), DRIFT), 'passed');
    }
    age(input, 'software-drift', 171);
    const out = report(input);
    assert.equal(rowOf(out, DRIFT), 'no data');
    assert.match(out.embed.description, /the limit is 170 h/);
  },
  'an old failure stays failed'() {
    const input = base();
    age(input, 'guest-backups', 60);
    set(input, 'guest-backups', 'now', 0);
    assert.equal(rowOf(report(input), BACKUPS), 'failed');
  },
  'failed earlier this week, passes now'() {
    const input = base();
    set(input, 'guest-backups', 'failed', NOW - 48 * HOUR);
    const out = report(input);
    assert.equal(rowOf(out, BACKUPS), 'failed');
    assert.match(out.embed.description, /Failed this week, until Sun 3 Jan\. It passes again now\./);
  },
  'a gap in the week is no data, not passed'() {
    const input = base();
    set(input, 'guest-backups', 'worst', 60 * HOUR);
    const out = report(input);
    assert.equal(rowOf(out, BACKUPS), 'no data');
    assert.match(out.embed.description, /60 h old, the limit is 26 h/);
  },
  'Prometheus was away for a part of the week: no data, not passed'() {
    const input = base();
    set(input, 'guest-backups', 'seen', 2016 - 25 * 12);
    assert.equal(rowOf(report(input), BACKUPS), 'passed');
    set(input, 'guest-backups', 'seen', 2016 - 72 * 12);
    const out = report(input);
    assert.equal(rowOf(out, BACKUPS), 'no data');
    assert.match(out.embed.description, /Prometheus has no values for 72 h of the week\. It passes now\./);
  },
  'the check could not run'() {
    const input = base();
    set(input, 'guest-backups', 'now', -1);
    assert.equal(rowOf(report(input), BACKUPS), 'no data');
  },
  'off on purpose has its own row'() {
    const input = base();
    set(input, 'guest-backups', 'now', 3);
    const out = report(input);
    assert.equal(rowOf(out, BACKUPS), 'off on purpose');
    assert.match(out.embed.description, /⏸️ 1 off on purpose/);
    assert.match(out.embed.description, /⏸️ \*\*Backups\*\* · CIS 11\.2/);
  },
  'one series missing is never passed'() {
    for (const m of ['now', 'last', 'max', 'worst', 'seen']) {
      const input = base();
      set(input, 'guest-backups', m, undefined);
      assert.equal(rowOf(report(input), BACKUPS), 'no data', m);
    }
  },
  'odd values are never passed'() {
    for (const [m, value] of [['now', 'NaN'], ['now', '2'], ['last', '0'], ['last', 'NaN'], ['last', NOW + 5 * HOUR], ['max', '0'], ['max', 'NaN'], ['worst', 'NaN'], ['seen', 'NaN'], ['seen', '0']]) {
      const input = base();
      set(input, 'guest-backups', m, value);
      assert.equal(rowOf(report(input), BACKUPS), 'no data', m + '=' + value);
    }
  },
  'Prometheus unreachable, wrong or empty: no data everywhere'() {
    const empty = ok({ status: 'success', data: { resultType: 'vector', result: [] } });
    for (const metrics of [REFUSED, {}, { statusCode: 503, body: 'x' }, ok({ status: 'error' }), ok('<html>'), empty]) {
      const input = base();
      input.metrics = metrics;
      const out = report(input);
      assert.deepEqual(out.counts, { failed: 0, nodata: 3, off: 0, passed: 4 });
      assert.ok(!/passed: .*(Backups|Software|Certificate)/.test(out.embed.description));
    }
  },
  'a check that n8n does not know yet shows by itself'() {
    const input = base();
    for (const [m, value] of [['now', 1], ['last', NOW - HOUR], ['max', 26 * HOUR], ['worst', 25 * HOUR], ['seen', 2016]]) set(input, 'brand-new', m, value);
    assert.equal(rowOf(report(input), 'Brand-new'), 'passed');
    set(input, 'brand-new', 'now', 0);
    const out = report(input);
    assert.match(out.embed.description, /❌ \*\*Brand-new\*\* · CIS — · NIST — · ISO —/);
    assert.match(out.embed.description, /New check: its numbers come with the next n8n run\./);
  },
  'certificates: 13 days left, one without, none at all'() {
    const name = 'Certificate of the sites';
    const input = base();
    set(input, '', 'certdays', 13.9);
    assert.equal(rowOf(report(input), name), 'failed');
    set(input, '', 'certdays', 40);
    set(input, '', 'certmissing', 1);
    assert.equal(rowOf(report(input), name), 'no data');
    set(input, '', 'certmissing', undefined);
    assert.equal(rowOf(report(input), name), 'no data');
    set(input, '', 'certmissing', 0);
    set(input, '', 'certdays', undefined);
    assert.equal(rowOf(report(input), name), 'no data');
  },
  'CI job failed: a row with a link'() {
    const input = base();
    job(input, 'image-scan').conclusion = 'failure';
    const out = report(input);
    assert.equal(rowOf(out, SCAN), 'failed');
    assert.match(out.embed.description, /\[Open the run\]\(https:\/\/github\.com\/ixphat\/homelab-iac\/actions\/runs\/50744356590\)/);
  },
  'CI job skipped, cancelled, missing or still running: no data'() {
    for (const conclusion of ['skipped', 'cancelled', 'neutral', null, undefined]) {
      const input = base();
      job(input, 'image-scan').conclusion = conclusion;
      assert.equal(rowOf(report(input), SCAN), 'no data', String(conclusion));
    }
    const input = base();
    input.jobs.body.jobs = input.jobs.body.jobs.filter((entry) => entry.name !== 'image-scan');
    assert.equal(rowOf(report(input), SCAN), 'no data');
  },
  'CI step skipped because an earlier one failed: no data, and the job itself failed'() {
    const input = base();
    job(input, 'ansible-lint').conclusion = 'failure';
    job(input, 'ansible-lint').steps[1].conclusion = 'skipped';
    const out = report(input);
    assert.equal(rowOf(out, 'Due dates'), 'no data');
    assert.equal(rowOf(out, 'CI job ansible-lint'), 'failed');
  },
  'a failed CI job outside the list shows by itself, one inside it only once'() {
    const input = base();
    job(input, 'checkov').conclusion = 'failure';
    job(input, 'ansible-lint').conclusion = 'failure';
    job(input, 'ansible-lint').steps[1].conclusion = 'failure';
    const out = report(input);
    assert.equal(rowOf(out, 'CI job checkov'), 'failed');
    assert.equal(rowOf(out, 'Due dates'), 'failed');
    assert.equal(out.counts.failed, 2);
  },
  'a CI job outside the list that was cancelled shows as no data'() {
    const input = base();
    job(input, 'checkov').conclusion = 'cancelled';
    assert.equal(rowOf(report(input), 'CI job checkov'), 'no data');
  },
  'CI run old, running, unreachable, or jobs of another run: no data'() {
    const changes = {
      old: (input) => { input.runs.body.workflow_runs[0].created_at = '2026-12-28T06:37:04Z'; },
      running: (input) => { input.runs.body.workflow_runs[0].status = 'in_progress'; },
      none: (input) => { input.runs.body.workflow_runs = []; },
      refused: (input) => { input.runs = REFUSED; input.jobs = REFUSED; },
      limited: (input) => { input.runs = { statusCode: 403, body: { message: 'API rate limit exceeded' } }; },
      'no jobs': (input) => { input.jobs = REFUSED; },
      'other run': (input) => { for (const entry of input.jobs.body.jobs) entry.run_id = 1; },
      'no date': (input) => { delete input.runs.body.workflow_runs[0].created_at; },
    };
    for (const [name, change] of Object.entries(changes)) {
      const input = base();
      change(input);
      assert.deepEqual(report(input).counts, { failed: 0, nodata: 4, off: 0, passed: 3 }, name);
    }
  },
  'due soon: plain words, ID in brackets, overdue on top and marked'() {
    const input = base();
    input.roadmap.data = ROADMAP.join('\n');
    const block = report(input).embed.description.split('**Due soon**\n')[1].split('\n');
    assert.deepEqual(block, [
      '‼️ **Overdue since 4 Jan**: PC baseline evidence (B-02)',
      '10 Jan: Follow-up of INC-006 (B-126)',
      '10 Jan: CISO Assistant trial on the ExpertBook (B-131)',
      '27 Jan: make the USB copy',
      '31 Jan: check each new Hermes release (B-125)',
      '31 Jan: this exception ends: Hermes v1.0.7 runs with six fixable Criticals (R-074)',
    ]);
  },
  'due soon: a risk keeps the words before its colon'() {
    const input = base();
    input.roadmap.data += '\n| review 2027-01-20 | R-079: n8n taken over: it reads every metric | Accept | [risk-register.md](risk-register.md#r-079) |';
    assert.match(report(input).embed.description, /\n20 Jan: look at this risk again: n8n taken over \(R-079\)/);
  },
  'due dates: failed when the list in the report has an overdue item, also if the Monday check passed'() {
    const row = (input) => {
      const lines = report(input).embed.description.split('\n');
      return lines.slice(lines.findIndex((line) => line.includes('**Due dates**'))).slice(0, 2);
    };
    const step = (input, conclusion) => { job(input, 'ansible-lint').steps[1].conclusion = conclusion; };
    const input = base();
    assert.equal(rowOf(report(input), 'Due dates'), 'passed');
    input.roadmap.data = ROADMAP.join('\n');
    let [head, detail] = row(input);
    assert.match(head, /^❌ /);
    assert.match(detail, /^The list in this report: 1 overdue\. The Monday check on GitHub: Passed, Mon 4 Jan\. \[Open the list\]\(https:.*\/docs\/roadmap\.md\)$/);
    step(input, 'failure');
    assert.match(row(input)[1], /1 overdue\. The Monday check on GitHub: Failed on Mon 4 Jan\. \[Open the list\]/);
    input.roadmap = base().roadmap;
    [head, detail] = row(input);
    assert.match(head, /^❌ /);
    assert.match(detail, /nothing overdue\. The Monday check on GitHub: Failed on Mon 4 Jan\. \[Open the run\]/);
    step(input, 'success');
    input.roadmap = REFUSED;
    [head, detail] = row(input);
    assert.match(head, /^⚠️ /);
    assert.match(detail, /could not be read\. The Monday check on GitHub: Passed, Mon 4 Jan\. \[Open the list\]/);
    input.runs = REFUSED;
    input.roadmap = { statusCode: 200, data: ROADMAP.join('\n') };
    assert.match(row(input).join(' '), /^❌ .* 1 overdue\. The Monday check on GitHub: GitHub gave no weekly run\. \[Open the list\]/);
  },
  'links: a failed check brings the one of its alert, no data the matching help, an unknown check the overview'() {
    const input = base();
    input.settings = structuredClone(real);
    for (const [name, check] of Object.entries(real.checks)) {
      set(input, name, 'now', 0);
      assert.match(check.text, /\]\(https:[^)\s]+\)/, 'the alert of ' + name + ' has a link');
    }
    set(input, 'brand-new', 'now', 0);
    const file = report(input).file;
    assert.match(file, /\| failed \| Photo disk \|.*\[What to do\]\(https:.*alert-help\.md#a-disk-is-almost-full\)/);
    assert.match(file, /\| failed \| Installed software \|.*\[What to do\]\(https:.*alert-help\.md#software-changed\)/);
    assert.match(file, /\| failed \| Unknown access \|.*\[What to do\]\(https:.*alert-help\.md#unknown-access\)/);
    assert.ok(!/approve it|act now/.test(file), 'a link reads like advice');
    assert.match(file, /\| failed \| Brand-new \|.*\[Open the overview\]\(https:\/\/grafana\..*\/d\/homelab-overview\)/);
    set(input, 'software-drift', 'now', -1);
    assert.match(report(input).file, /\| no data \| Installed software \|.*\[What to do\]\(https:.*alert-help\.md#the-morning-checks-do-not-run\)/);
    input.metrics = REFUSED;
    assert.match(report(input).file, /\| no data \| Installed software \|.*alert-help\.md#some-measurements-are-missing\)/);
    const help = fs.readFileSync(path.join(import.meta.dirname, '../docs/runbooks/alert-help.md'), 'utf8');
    const anchors = [...help.matchAll(/^## (.*)$/gm)].map((match) => match[1].toLowerCase().replace(/[^a-z0-9 -]/g, '').replace(/ /g, '-'));
    for (const [, anchor] of JSON.stringify(real).matchAll(/alert-help\.md#([a-z0-9-]+)/g)) assert.ok(anchors.includes(anchor), 'no section #' + anchor);
  },
  'an overdue item never disappears'() {
    const input = base();
    input.roadmap.data = ROADMAP.join('\n');
    input.now = NOW + 200 * 24 * HOUR;
    const out = report(input);
    assert.match(out.embed.description, /\*\*Due soon\*\*\n‼️ \*\*Overdue since 4 Jan\*\*: PC baseline/);
    assert.match(out.embed.description, /‼️ \*\*Overdue since 15 May\*\*: move the domain to the new registrar/);
    assert.match(out.embed.description, /look at 2 risks again \(R-048 to R-050\)/);
    assert.ok(!out.embed.description.includes('B-55'), 'an "after" date is no deadline');
    assert.match(out.embed.description, /: independent security audit of the repo, due 2027-02-15 \(B-19\)/);
  },
  'many overdue items: the hidden ones are counted'() {
    const input = base();
    const line = (n) => '| due 2026-12-' + (10 + (n % 20)) + ' | B-' + (200 + n) + ': Something that takes a good many words to describe, number ' + n + ' | Open | [x](x) |';
    input.roadmap.data = '# Roadmap\n' + Array.from({ length: 60 }, (_, n) => line(n)).join('\n');
    const out = report(input);
    assert.match(out.embed.description, /… and \d+ more in the file, \d+ of them ‼️ overdue$/);
    assert.equal(out.file.split('\n').filter((entry) => entry.startsWith('| **OVERDUE**')).length, 60);
  },
  'roadmap unreadable is said, not hidden'() {
    for (const roadmap of [REFUSED, {}, { statusCode: 404, data: 'Not Found' }, { statusCode: 200, data: '<html>' }, { statusCode: 200, data: '# Roadmap\nnew format' }]) {
      const input = base();
      input.roadmap = roadmap;
      const out = report(input);
      assert.match(out.embed.description, /\*\*Due soon\*\*\n⚠️ No data: the due dates could not be read\.$/);
      assert.notEqual(out.embed.color, 0x5cb85c);
    }
  },
  'the real docs/roadmap.md: every dated row is understood'() {
    const input = base();
    const text = fs.readFileSync(path.join(import.meta.dirname, '../docs/roadmap.md'), 'utf8');
    input.roadmap.data = text;
    input.now = Date.parse('2030-01-01') / 1000;
    const rows = text.split('\n').filter((line) => /^\| [a-z ]+ \d{4}-\d\d-\d\d \|/.test(line) && !line.startsWith('| after '));
    assert.ok(rows.length > 10);
    assert.equal(report(input).file.split('\n').filter((entry) => entry.startsWith('| **OVERDUE**')).length, rows.length);
    assert.ok(rows.some((line) => line.includes(' 2027-05-15 | Move the domain to the new registrar |')), 'the domain date is in the roadmap');
    for (const start of Object.keys(real.words)) assert.ok(rows.some((line) => line.includes('| ' + start)), 'no roadmap item starts with: ' + start);
  },
  'everything fails: inside the limit, every row still named or counted'() {
    const input = base();
    input.settings = structuredClone(real);
    for (const name of Object.keys(real.checks)) {
      set(input, name, 'now', 0);
      set(input, name, 'last', NOW - HOUR);
    }
    set(input, '', 'certdays', 2);
    for (const entry of input.jobs.body.jobs) {
      entry.conclusion = 'failure';
      for (const step of entry.steps) step.conclusion = 'failure';
    }
    input.now += 200 * 24 * HOUR;
    input.runs.body.workflow_runs[0].created_at = '2027-07-20T06:37:04Z';
    const out = report(input);
    assert.equal(out.counts.passed, 0);
    assert.equal(out.counts.failed, Object.keys(real.checks).length + 1 + 5);
    assert.ok(!out.embed.description.includes('✅ 0 passed:'));
    const named = out.embed.description.split('\n').filter((line) => line.startsWith('❌ **')).length;
    const more = Number(/… and (\d+) more: /.exec(out.embed.description)?.[1] ?? 0);
    assert.equal(named + more, out.counts.failed);
    for (const line of out.file.split('\n').filter((entry) => entry.startsWith('| failed |'))) {
      assert.ok(out.embed.description.includes(line.split(' | ')[1]), 'named in Discord: ' + line.split(' | ')[1]);
    }
    assert.match(out.embed.description, /\*\*Due soon\*\*\n‼️/);
  },
  '100 failed checks with long names: still inside the limit'() {
    const input = base();
    for (let n = 0; n < 100; n += 1) {
      input.settings.checks['long-' + n] = { what: 'the check with a very long name that says a lot of things, number ' + n, cis: ['4.1', '7.1', '11.2'] };
      set(input, 'long-' + n, 'now', 0);
    }
    const out = report(input);
    assert.equal(out.counts.failed, 100);
    assert.match(out.embed.description, /… and \d+ more: ❌ .* and others\. Reasons and links are in the file/);
  },
  '60 passed checks: the line is cut between two names'() {
    const input = base();
    for (let n = 0; n < 60; n += 1) {
      const name = 'extra-' + n;
      input.settings.checks[name] = { what: 'the extra thing ' + n, cis: [] };
      for (const [m, value] of [['now', 1], ['last', NOW - HOUR], ['max', 26 * HOUR], ['worst', 25 * HOUR], ['seen', 2016]]) set(input, name, m, value);
    }
    const line = report(input).embed.description.split('\n').find((entry) => entry.startsWith('✅ 67 passed: '));
    assert.ok(line.length <= 400);
    assert.match(line, /, Extra thing \d+ and \d+ more$/);
    const shown = line.replace('✅ 67 passed: ', '').replace(/ and \d+ more$/, '').split(', ').length;
    assert.equal(shown + Number(/ and (\d+) more$/.exec(line)[1]), 67);
  },
  'a run by hand is marked and never counts as the weekly one'() {
    const input = base();
    input.mode = 'test';
    const out = report(input);
    assert.match(out.embed.title, /^TEST, not the weekly run · /);
    assert.equal(out.ping, '/log');
    assert.equal(out.name, 'report-2027-01-05-test.md');
  },
  'text from outside cannot make links, mentions or table cells'() {
    const input = base();
    input.jobs.body.jobs.push({ run_id: 50744356590, name: '[x](http://evil.test) @everyone | <@1>', conclusion: 'failure', steps: [] });
    const out = report(input);
    assert.ok(!/\]\(http:\/\/evil|@everyone|<@/.test(out.embed.description + out.file));
  },
};

let failed = 0;
for (const [name, test] of Object.entries(cases)) {
  try {
    test();
  } catch (error) {
    failed += 1;
    console.error('FAIL ' + name + '\n  ' + error.message);
  }
}
if (process.argv.includes('--show')) {
  const input = base();
  set(input, 'guest-backups', 'now', 0);
  age(input, 'software-drift', 200);
  input.roadmap.data = ROADMAP.join('\n');
  const out = report(input);
  console.log(out.embed.title + '\n' + out.embed.description + '\n\n----- ' + out.name + '\n' + out.file);
}
console.log('n8n report: ' + (Object.keys(cases).length - failed) + ' of ' + Object.keys(cases).length + ' cases pass');
process.exit(failed > 0 ? 1 : 0);
