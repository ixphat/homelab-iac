// ADR-015: the weekly report. Ansible puts this file into the field of the node "Report" (templates/workflow.json.j2)
// ADR-015: two closing braces in a row would end the n8n field here, so nested ones have a space or a new line between them
(() => {
  const now = $now.toMillis();
  const settings = $('Settings').first().json;
  const metrics = $('Checks').first().json;
  const runs = $('CI run').first().json;
  const jobs = $('CI jobs').first().json;
  const roadmap = $('Due dates').first().json;
  const test = $execution.mode === 'test';

  const HOUR = 3600;
  const DESCRIPTION_MAX = 4000; // ADR-015: Discord takes 4096 in a description and 6000 in a whole embed
  const DUE_MAX = 1000;
  const PASSED_MAX = 400;
  const REST_MAX = 500;
  const REPO = 'https://github.com/ixphat/homelab-iac';

  // Bangkok has no summer time, so a fixed +7 hours is enough
  const local = (ms) => new Date(ms + 7 * HOUR * 1000).toISOString();
  const today = local(now).slice(0, 10);
  const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const dayMonth = (iso) => {
    const year = iso.slice(0, 4) === today.slice(0, 4) ? '' : ' ' + iso.slice(0, 4);
    return Number(iso.slice(8, 10)) + ' ' + MONTHS[Number(iso.slice(5, 7)) - 1] + year;
  };
  const day = (ms) => WEEKDAYS[new Date(ms + 7 * HOUR * 1000).getUTCDay()] + ' ' + dayMonth(local(ms).slice(0, 10));
  const stamp = (ms) => local(ms).slice(0, 16).replace('T', ' ') + ' +07';

  const clean = (text) => String(text).replace(/[`*_~|<>@[\]\\]/g, ' ').replace(/\s+/g, ' ').trim();
  const cut = (text, max) => {
    if (text.length <= max) return text;
    return text.slice(0, max).replace(/\s+\S*$/, '').replace(/[ ,.:;(-]+$/, '') + '…';
  };
  const title = (what) => {
    const text = cut(clean(what).replace(/^the /, ''), 60);
    return text.charAt(0).toUpperCase() + text.slice(1);
  };

  const numbers = (cis) => {
    const map = settings.map ?? {};
    const all = (key) => [...new Set((cis ?? []).flatMap((id) => (map[id] ?? {})[key] ?? []))];
    const text = (list) => (list.length > 0 ? list.join(', ') : '—');
    return { cis: text(cis ?? []), nist: text(all('nist')), iso: text(all('iso')) };
  };

  const LINKS = settings.links;
  const link = (label, url) => '[' + label + '](' + url + ')';
  const rows = [];
  const add = (state, what, cis, detail, evidence, where) => {
    rows.push({ state, name: title(what), numbers: numbers(cis), detail, evidence, link: ['failed', 'nodata'].includes(state) ? where : '' });
  };

  // Checks on pve, and the certificates: both from Prometheus
  const answered = metrics.statusCode === 200 && metrics.body?.status === 'success' && Array.isArray(metrics.body?.data?.result);
  const found = {};
  for (const series of answered ? metrics.body.data.result : []) {
    const name = series.metric.check ?? '';
    found[name] = found[name] ?? {};
    found[name][series.metric.m] = Number(series.value[1]);
  }

  const judge = (got) => {
    const last = got.last > 0 ? day(got.last * 1000) : 'never';
    if (got.now === 0) return ['failed', 'Last result: failed, ' + last + '.'];
    if (got.now !== 1 && got.now !== 3) return ['nodata', 'The check could not run. Last real result: ' + last + '.'];
    if (!(got.last > 0) || !(got.max > 0) || !(got.worst >= 0)) return ['nodata', 'The age of the result is unknown.'];
    const age = now / 1000 - got.last;
    if (age < -HOUR) return ['nodata', 'The result has a time in the future.'];
    const limit = Math.round(got.max / HOUR) + ' h';
    if (age > got.max) return ['nodata', 'No fresh result: the last one is from ' + last + ', the limit is ' + limit + '.'];
    if (got.failed > 0) return ['failed', 'Failed this week, until ' + day(got.failed * 1000) + '. It passes again now.'];
    if (got.worst > got.max) return ['nodata', 'No result for a part of the week (' + Math.round(got.worst / HOUR) + ' h old, the limit is ' + limit + '). It passes now.'];
    // ADR-015: one value each 5 minutes; what happened in a hole is unknown
    const hole = 7 * 24 * HOUR - got.seen * 300;
    if (!(hole <= got.max)) return ['nodata', 'Prometheus has no values for ' + (hole > 0 ? Math.round(hole / HOUR) + ' h' : 'a part') + ' of the week. It passes now.'];
    if (got.now === 3) return ['off', 'Switched off on purpose.'];
    return ['passed', 'Passed, ' + last + '.'];
  };

  const checks = settings.checks ?? {};
  const names = [...Object.keys(checks), ...Object.keys(found).filter((name) => name !== '' && !(name in checks))];
  for (const name of names) {
    const known = checks[name] ?? { what: name, cis: [] };
    const got = found[name] ?? {};
    let [state, detail] = ['nodata', 'Prometheus did not answer.'];
    if (answered) [state, detail] = 'now' in got ? judge(got) : ['nodata', 'Prometheus has no result of this check.'];
    if (!(name in checks)) detail += ' New check: its numbers come with the next n8n run.';
    const values = ['now', 'last', 'max', 'failed', 'worst', 'seen'].filter((key) => key in got).map((key) => key + '=' + Math.round(got[key]));
    const own = String(known.text ?? '').match(/\[[^\]]+\]\(https:[^)\s]+\)/);
    let where = link('What to do', LINKS.checks);
    if (state === 'failed') where = own ? own[0].replace(/^\[[^\]]+\]/, '[What to do]') : link('Open the overview', LINKS.overview);
    else if (!('now' in got) || detail.startsWith('Prometheus ')) where = link('What to do', LINKS.prometheus);
    add(state, known.what, known.cis, detail, 'check ' + clean(name) + ': ' + (values.join(' ') || 'nothing'), where);
  }

  const sites = found[''] ?? {};
  let site = ['nodata', answered ? 'Prometheus has no result of this check.' : 'Prometheus did not answer.'];
  if (sites.certdays < settings.certificates.days) site = ['failed', 'The first one runs out in ' + Math.floor(sites.certdays) + ' days.'];
  else if (sites.certmissing > 0) site = ['nodata', sites.certmissing + ' sites showed no certificate.'];
  else if (sites.certdays >= 0 && sites.certmissing === 0) site = ['passed', 'The first one runs out in ' + Math.floor(sites.certdays) + ' days.'];
  add(site[0], settings.certificates.what, settings.certificates.cis, site[1],
    'certdays=' + (sites.certdays?.toFixed(1) ?? 'nothing') + ' certmissing=' + (sites.certmissing ?? 'nothing'),
    site[0] === 'failed' ? link('Open the overview', LINKS.overview) : link('What to do', LINKS.prometheus));

  // Due dates: the generated roadmap. "after" is a start date there, not a deadline
  const roadmapText = roadmap.statusCode === 200 ? String(roadmap.data ?? roadmap.body ?? '') : '';
  const dated = [];
  for (const line of roadmapText.split('\n')) {
    const match = line.match(/^\| ([a-z][a-z ]*) (\d{4}-\d\d-\d\d) \| (.+?) \| (.*?) \| (.*) \|$/);
    if (match && match[1] !== 'after') dated.push({ kind: match[1], date: match[2], item: match[3] });
  }
  const dueKnown = roadmapText.startsWith('# Roadmap') && dated.length > 0;
  const overdue = dated.filter((entry) => entry.date < today).length;

  // The weekly CI run on GitHub
  const run = runs.statusCode === 200 ? (runs.body?.workflow_runs ?? [])[0] : undefined;
  const runId = /^\d+$/.test(String(run?.id)) ? String(run.id) : '';
  const runUrl = REPO + '/actions' + (runId ? '/runs/' + runId : '');
  const started = Date.parse(run?.created_at ?? '');
  const jobList = jobs.statusCode === 200 && Array.isArray(jobs.body?.jobs) ? jobs.body.jobs.filter((job) => String(job.run_id) === runId) : [];
  const conclude = (part) => {
    if (part?.conclusion === 'success') return ['passed', 'Passed, ' + day(started) + '.'];
    if (['failure', 'timed_out'].includes(part?.conclusion)) return ['failed', 'Failed on ' + day(started) + '.'];
    return ['nodata', 'It did not run or did not finish.'];
  };
  const runLink = runId ? link('Open the run', runUrl) : link('Open the CI page', REPO + '/actions/workflows/security.yml');
  let runProblem = '';
  if (!runId || !(started > 0)) runProblem = 'GitHub gave no weekly run.';
  else if (now - started > settings.ci_max_age_hours * HOUR * 1000) runProblem = 'No fresh result: the last weekly run is from ' + day(started) + '.';
  else if (run.status !== 'completed') runProblem = 'The weekly run has not finished.';
  else if (jobList.length === 0) runProblem = 'GitHub gave no results of the weekly run.';
  const failedJobs = new Set();
  for (const item of settings.ci ?? []) {
    const job = jobList.find((entry) => entry.name === item.job);
    const part = item.step ? (job?.steps ?? []).find((entry) => entry.name === item.step) : job;
    let [state, detail] = runProblem ? ['nodata', runProblem] : conclude(part);
    let [evidence, where] = ['CI job ' + item.job + (item.step ? ', step ' + item.step : '') + ': ' + (part?.conclusion ?? 'nothing'), runLink];
    if (state === 'failed') failedJobs.add(item.job);
    if (item.list) {
      const list = !dueKnown ? 'nodata' : overdue > 0 ? 'failed' : 'passed';
      const says = { failed: overdue + ' overdue', nodata: 'could not be read', passed: 'nothing overdue' }[list];
      detail = 'The list in this report: ' + says + '. The Monday check on GitHub: ' + detail;
      evidence += '; list: ' + (dueKnown ? 'overdue=' + overdue : 'nothing');
      if (list === 'failed' || (list === 'nodata' && state !== 'failed')) where = link('Open the list', LINKS.roadmap);
      state = [state, list].includes('failed') ? 'failed' : [state, list].includes('nodata') ? 'nodata' : 'passed';
    }
    add(state, item.what, item.cis, detail, evidence, where);
  }
  const wholeJobs = (settings.ci ?? []).filter((item) => !item.step).map((item) => item.job);
  for (const job of runProblem ? [] : jobList) {
    const [state, detail] = conclude(job);
    if (state !== 'passed' && !wholeJobs.includes(job.name) && !failedJobs.has(job.name)) {
      add(state, 'CI job ' + job.name, [], detail, 'CI job ' + clean(job.name) + ': ' + (job.conclusion ?? 'nothing'), runLink);
    }
  }

  // The block "Due soon"
  const horizon = local(now + settings.due_days * 24 * HOUR * 1000).slice(0, 10);
  const words = (entry) => {
    const own = Object.entries(settings.words ?? {}).find(([start]) => entry.item.startsWith(start));
    if (own) return own[1];
    const [, id, rest] = entry.item.match(/^(?:((?:B|R|ADR)-\d+[a-z]?): )?(.*)$/);
    const papers = rest.split(', ').length;
    if (!id && rest.startsWith('Review: ')) return 'review ' + papers + (papers === 1 ? ' document' : ' documents');
    const title = id?.startsWith('R-') ? rest : rest.replace(/^[^:]{1,20}: /, '');
    const plain = cut(clean(title.split(/\. |; | \(|: |…/)[0]), 70);
    const lead = id?.startsWith('R-') ? { review: 'look at this risk again: ', expires: 'this exception ends: ' }[entry.kind] ?? '' : '';
    return lead + plain + (id ? ' (' + id + ')' : '');
  };
  const wanted = dated.filter((entry) => entry.date <= horizon).sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0));
  const due = [];
  for (const entry of wanted) {
    const isRisk = entry.kind === 'review' && /^R-\d+: /.test(entry.item);
    const group = isRisk ? due.find((other) => other.risks && other.date === entry.date) : undefined;
    if (group) group.risks.push(entry.item.split(':')[0]);
    else due.push({ date: entry.date, overdue: entry.date < today, text: words(entry), risks: isRisk ? [entry.item.split(':')[0]] : undefined });
  }
  for (const entry of due) {
    if (entry.risks?.length > 1) entry.text = 'look at ' + entry.risks.length + ' risks again (' + entry.risks[0] + ' to ' + entry.risks[entry.risks.length - 1] + ')';
  }
  const dueLine = (entry) => (entry.overdue ? '‼️ **Overdue since ' + dayMonth(entry.date) + '**: ' : dayMonth(entry.date) + ': ') + entry.text;
  let dueBlock = '**Due soon**\n';
  if (!dueKnown) dueBlock += '⚠️ No data: the due dates could not be read.';
  else if (due.length === 0) dueBlock += 'Nothing in the next ' + settings.due_days + ' days.';
  else {
    const lines = due.map(dueLine);
    let shown = 0;
    while (shown < lines.length && dueBlock.length + lines[shown].length + 1 <= DUE_MAX - 60) {
      dueBlock += lines[shown] + '\n';
      shown += 1;
    }
    const hidden = due.slice(shown);
    const hiddenOverdue = hidden.filter((entry) => entry.overdue).length;
    if (hidden.length > 0) dueBlock += '… and ' + hidden.length + ' more in the file' + (hiddenOverdue > 0 ? ', ' + hiddenOverdue + ' of them ‼️ overdue' : '');
    dueBlock = dueBlock.trim();
  }

  // The message
  const ICONS = { failed: '❌', nodata: '⚠️', off: '⏸️', passed: '✅' };
  const LABELS = { failed: 'failed', nodata: 'no data', off: 'off on purpose', passed: 'passed' };
  const ORDER = ['failed', 'nodata', 'off', 'passed'];
  const count = (state) => rows.filter((row) => row.state === state).length;
  const counts = ORDER.filter((state) => state !== 'off' || count(state) > 0).map((state) => ICONS[state] + ' ' + count(state) + ' ' + LABELS[state]).join(' · ');
  rows.sort((a, b) => ORDER.indexOf(a.state) - ORDER.indexOf(b.state));

  const passed = rows.filter((row) => row.state === 'passed').map((row) => row.name);
  let passedLine = '';
  if (passed.length > 0) {
    const start = ICONS.passed + ' ' + passed.length + ' passed: ';
    let shown = passed.length;
    const text = () => start + passed.slice(0, shown).join(', ') + (shown < passed.length ? ' and ' + (passed.length - shown) + ' more' : '');
    while (shown > 1 && text().length > PASSED_MAX) shown -= 1;
    passedLine = text();
  }

  const open = rows.filter((row) => row.state !== 'passed');
  const short = open.map((row) => ICONS[row.state] + ' **' + row.name + '** · CIS ' + row.numbers.cis + ' · NIST ' + row.numbers.nist + ' · ISO ' + row.numbers.iso);
  const full = open.map((row, i) => short[i] + '\n' + row.detail + (row.link ? ' ' + row.link : ''));
  const budget = DESCRIPTION_MAX - counts.length - passedLine.length - dueBlock.length - 8;
  const size = (lines) => lines.reduce((sum, line) => sum + line.length + 1, 0);
  // Too long: no reasons, then the last rows only by name
  const rest = (hidden) => {
    if (hidden.length === 0) return '… the reasons are in the file';
    let named = hidden.length;
    const text = () => '… and ' + hidden.length + ' more: ' + hidden.slice(0, named).map((row) => ICONS[row.state] + ' ' + row.name).join(', ')
      + (named < hidden.length ? ' and others' : '') + '. Reasons and links are in the file';
    while (named > 1 && text().length > REST_MAX) named -= 1;
    return text();
  };
  let body = full;
  if (size(body) > budget) {
    const linked = open.map((row, i) => short[i] + (row.link ? ' · ' + row.link : ''));
    let shown = linked.length;
    const cutBody = () => [...linked.slice(0, shown), rest(open.slice(shown))];
    while (shown > 0 && size(cutBody()) > budget) shown -= 1;
    body = cutBody();
  }
  const heading = (test ? 'TEST, not the weekly run · ' : '') + 'Weekly control report · ' + day(now);
  const description = [counts, body.join('\n'), passedLine, dueBlock].filter((part) => part !== '').join('\n\n');

  // The file: every row with its evidence
  const cell = (text) => String(text).replace(/\|/g, '/').replace(/\s+/g, ' ');
  const file = [
    '# ' + heading,
    '',
    counts,
    '',
    '- Made: ' + stamp(now),
    '- Weekly CI run: ' + (runId && started > 0 ? runUrl + ', started ' + stamp(started) + ', commit ' + clean(run.head_sha) : 'none'),
    '- Prometheus on CT 116, asked at that time:',
    '',
    '```',
    settings.query,
    '```',
    '',
    '| State | Control | CIS | NIST CSF | ISO 27001 | Result | Evidence |',
    '|---|---|---|---|---|---|---|',
    ...rows.map((row) => '| ' + [LABELS[row.state], row.name, row.numbers.cis, row.numbers.nist, row.numbers.iso, row.detail + (row.link ? ' ' + row.link : ''), row.evidence].map(cell).join(' | ') + ' |'),
    '',
    'Evidence values: `now` 1 passed, 0 failed, -1 could not run, 3 off on purpose; `last` time of the last real result; `max` its age limit in seconds; '
      + '`failed` last time in 7 days that it showed failed; `worst` its highest age in 7 days; `seen` how many of the 2016 values of the week Prometheus has.',
    '',
    '## Due soon',
    '',
    ...(!dueKnown ? ['No data: docs/roadmap.md could not be read.'] : wanted.length === 0 ? ['Nothing in the next ' + settings.due_days + ' days.'] : [
      '| Date | Item |',
      '|---|---|',
      ...wanted.map((entry) => '| ' + (entry.date < today ? '**OVERDUE** ' : '') + entry.kind + ' ' + entry.date + ' | ' + cell(entry.item) + ' |'),
    ]),
    '',
  ].join('\n');

  const color = count('failed') > 0 ? 0xd9534f : count('nodata') > 0 || !dueKnown || due.some((entry) => entry.overdue) ? 0xf0ad4e : 0x5cb85c;
  return {
    embed: { title: heading, description, color },
    file,
    name: 'report-' + today + (test ? '-test' : '') + '.md',
    ping: test ? '/log' : '',
    counts: Object.fromEntries(ORDER.map((state) => [state, count(state)])),
  };
})()
