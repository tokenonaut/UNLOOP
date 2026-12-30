const promptText = document.getElementById('prompt');
const copy = document.getElementById('copy');
const statusLine = document.getElementById('status');

copy.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(promptText.textContent);
    statusLine.textContent = 'Copied. Paste into ChatGPT Custom Instructions.';
  } catch {
    const selection = window.getSelection();
    if (!selection) {
      statusLine.textContent = 'Select and copy the prompt above.';
      return;
    }
    const range = document.createRange();
    range.selectNodeContents(promptText);
    selection.removeAllRanges();
    selection.addRange(range);
    statusLine.textContent = 'Text selected. Use your device’s Copy command.';
  }
});
copy.hidden = false;

const access = document.getElementById('access');
let checkNumber = 0;

const guides = [
  ['start', 'Unloop instructions', 'before-closing'],
  ['skills', 'Unloop orchestration', 'unloop_verifier']
];

async function readPage(url) {
  let status = '';
  try {
    const response = await fetch(url, {
      mode: 'same-origin', cache: 'no-store', credentials: 'omit',
      redirect: 'error', referrerPolicy: 'no-referrer', signal: AbortSignal.timeout(10000)
    });
    status = 'HTTP ' + response.status + ' · ';
    if (response.status !== 200) return {error: status + 'guide unavailable'};
    if (!/^text\/html(?:;|$)/i.test(response.headers.get('content-type'))) {
      return {error: status + 'expected HTML'};
    }
    return {body: await response.text()};
  } catch (error) {
    return {error: status + (error.name === 'TimeoutError' ? 'timed out' : 'request failed')};
  }
}

function guideSet(body) {
  const markers = [...body.matchAll(/<p class="note">Guide set <code>([^<]*)<\/code><\/p>/g)];
  return markers.length === 1 && /^[a-f0-9]{12}$/.test(markers[0][1]) ? markers[0][1] : null;
}

async function checkGuide([name, title, lastSection], set) {
  const {body, error} = await readPage(name + '.html?v=' + set);
  if (error) return error;
  const revision = body.match(/<p class="note">Guide revision <code>([a-z]+-[a-f0-9]{12})<\/code><\/p>\s*<\/article>\s*<\/main>\s*<\/body>\s*<\/html>\s*$/);
  if (!body.includes('>' + title + '</h1>') || !body.includes('id="' + lastSection + '"')
      || !revision || !revision[1].startsWith(name + '-')) {
    return 'HTTP 200 · unexpected or incomplete guide';
  }
  if (guideSet(body) !== set) return null;
  return 'HTTP 200 · ' + revision[1];
}

access.addEventListener('toggle', async () => {
  const current = ++checkNumber;
  if (!access.open) return;
  const report = results => guides.forEach(([name], i) => {
    document.getElementById(name + '-result').textContent = name + '.html · ' + results[i];
  });
  report(['checking…', 'checking…']);
  const {body, error} = await readPage(document.getElementById('live-link').getAttribute('href'));
  if (current !== checkNumber) return;
  const set = !error && guideSet(body);
  // Verify the index but construct both requests from fixed paths.
  const links = [...(body || '').matchAll(/<a\b[^>]*\shref="([^"]*)"/g)]
    .map(match => match[1]).filter(href => href !== '#main');
  if (!set || links.length !== 2 || !guides.every(([name]) => links.includes(name + '.html?v=' + set))) {
    const message = 'live.html · ' + (error || 'invalid or stale index');
    return report([message, message]);
  }
  const results = await Promise.all(guides.map(guide => checkGuide(guide, set)));
  if (current !== checkNumber) return;
  if (results.includes(null)) results.fill('missing or mismatched guide set · live.html may be stale');
  report(results);
});
access.hidden = false;
