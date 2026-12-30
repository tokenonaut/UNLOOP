/* Offline site tests with a small DOM substitute. The source kit needs no browser or build step. */
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const read = file => fs.readFileSync(path.join(__dirname, '..', file), 'utf8');

function fixture(clipboard, selectionAvailable = true, fetch) {
  const elements = {
    copy: {hidden: true, addEventListener(type, cb) { this[type] = cb; }},
    access: {hidden: true, open: false, addEventListener(type, cb) { this[type] = cb; }},
    'live-link': {getAttribute: () => 'live.html'},
    'start-link': {getAttribute: () => 'start.html'},
    'skills-link': {getAttribute: () => 'skills.html'},
    'start-result': {textContent: ''},
    'skills-result': {textContent: ''},
    status: {textContent: ''},
    prompt: {textContent: read('docs/chatgpt.txt')}
  };
  let selected;
  vm.runInNewContext(read('site/app.js'), {
    document: {
      getElementById: name => elements[name],
      createRange: () => ({selectNodeContents(el) { this.element = el; }})
    },
    window: {
      getSelection: () => selectionAvailable ?
        {removeAllRanges() {}, addRange(range) { selected = range.element; }} : null
    },
    navigator: {clipboard}, fetch, AbortSignal
  });
  return {...elements, selected: () => selected};
}

test('the page exposes one prompt and a plain-text link without JavaScript', () => {
  const html = read('site/index.html');
  assert.equal(html.match(/<pre\b/g).length, 1);
  assert.match(html, /<pre id="prompt" tabindex="0">@@PROMPT@@<\/pre>/);
  assert.match(html, /href="chatgpt\.txt"/);
  assert.match(html, /id="live-link" href="live\.html"/);
  assert.match(html, /href="start\.html"/);
  assert.match(html, /href="skills\.html"/);
  assert.match(html, /<details id="access" hidden>\s*<summary>Check guide access<\/summary>/);
  assert.match(html, /href="setup\.html#verify-a-new-chat"/);
  assert.match(html, /href="unloop-guides\.txt" download/);
  assert.match(html, /href="sitemap\.xml"/);
  assert.equal(html.match(/<button\b/g).length, 1);
  assert.match(html, /<button [^>]*id="copy"[^>]*hidden/);
  assert.match(html, /<noscript>.*[Cc]opy/);
});

test('the copy button writes exactly the displayed prompt on request', async () => {
  const written = [];
  const ui = fixture({async writeText(value) { written.push(value); }});
  assert.equal(ui.copy.hidden, false);
  assert.deepEqual(written, []);
  await ui.copy.click();
  assert.deepEqual(written, [read('docs/chatgpt.txt')]);
  assert.match(ui.status.textContent, /Copied.*Custom Instructions/);
  assert.equal(ui.selected(), undefined);
});

test('denied or absent clipboard access selects the prompt for manual copying', async () => {
  for (const clipboard of [undefined, {async writeText() { throw Error('denied'); }}]) {
    const ui = fixture(clipboard);
    await ui.copy.click();
    assert.equal(ui.selected(), ui.prompt);
    assert.match(ui.status.textContent, /selected/);
  }
});

test('no selection API leaves the prompt available with manual instructions', async () => {
  const ui = fixture(undefined, false);
  await ui.copy.click();
  assert.equal(ui.prompt.textContent, read('docs/chatgpt.txt'));
  assert.equal(ui.selected(), undefined);
  assert.match(ui.status.textContent, /Select and copy/);
});

const setID = 'd1a2b3c4d5e6';
const marker = '<p class="note">Guide set <code>' + setID + '</code></p>';
const indexHTML = '<html><body><main><article><a href="start.html?v=' + setID + '">Instructions</a>' +
  '<a href="skills.html?v=' + setID + '">Skills</a>' + marker + '</article></main></body></html>';

function guideHTML(name) {
  const [title, section] = name === 'start'
    ? ['Unloop instructions', 'before-closing'] : ['Unloop orchestration', 'unloop_verifier'];
  return '<html><body><main><article><h1>' + title + '</h1><h2 id="' + section + '">End</h2>' +
    marker + '\n<p class="note">Guide revision <code>' + name + '-123456abcdef</code></p>\n</article></main>\n</body></html>';
}

function response(body, status = 200, type = 'text/html; charset=utf-8') {
  return {status, headers: new Headers({'Content-Type': type}), text: async () => body};
}

test('the exported guides pass the browser check with the same revisions as the attachment',
  {skip: !fs.existsSync(path.join(__dirname, '..', 'docs/live.html'))}, async () => {
    const ui = fixture(null, true, async url => response(read('docs/' + url.split('?')[0])));
    ui.access.open = true;
    await ui.access.toggle();
    for (const name of ['start', 'skills']) {
      const revision = read('docs/unloop-guides.txt').match(new RegExp(name + '-[0-9a-f]{12}'))[0];
      assert.equal(ui[name + '-result'].textContent, name + '.html · HTTP 200 · ' + revision);
    }
  });

test('guide checks only run on expansion and report both document revisions', async () => {
  const requests = [];
  const ui = fixture(null, true, async (url, options) => {
    requests.push({url, options});
    return response(url === 'live.html' ? indexHTML : guideHTML(url.split('.')[0]));
  });
  assert.equal(ui.access.hidden, false);
  assert.equal(requests.length, 0);
  ui.access.open = true;
  await ui.access.toggle();
  assert.deepEqual(requests.map(r => r.url), ['live.html', 'start.html?v=' + setID, 'skills.html?v=' + setID]);
  for (const {options} of requests) {
    assert.equal(options.cache, 'no-store');
    assert.equal(options.mode, 'same-origin');
    assert.equal(options.redirect, 'error');
    assert.equal(options.referrerPolicy, 'no-referrer');
    assert.equal(options.credentials, 'omit');
    assert.ok(options.signal instanceof AbortSignal);
  }
  for (const name of ['start', 'skills']) {
    assert.equal(ui[name + '-result'].textContent, name + '.html · HTTP 200 · ' + name + '-123456abcdef');
  }
  ui.access.open = false;
  await ui.access.toggle();
  assert.equal(requests.length, 3);
});

test('a missing or invalid live index stops the check before either guide request', async () => {
  for (const result of [
    response('', 404), response(indexHTML, 200, 'text/plain'), new TypeError('blocked'),
    response(indexHTML.replace(marker, '')), response(indexHTML.replace(marker, marker + marker)),
    response(indexHTML.replaceAll(setID, setID.toUpperCase())),
    response(indexHTML.replace(setID, '0123456789ab')),
    response(indexHTML.replace('start.html', 'https://other.invalid/start.html')),
    response(indexHTML.replace('skills.html', 'start.html'))
  ]) {
    const requests = [];
    const ui = fixture(null, true, async url => {
      requests.push(url);
      if (result instanceof Error) throw result;
      return result;
    });
    ui.access.open = true;
    await ui.access.toggle();
    assert.deepEqual(requests, ['live.html']);
    for (const name of ['start', 'skills']) assert.match(ui[name + '-result'].textContent, /live\.html/);
  }
});

test('mixed or missing guide sets cannot pass as a matching pair', async () => {
  for (const replacement of ['', marker + marker, marker.replace(setID, '000000000000')]) {
    const ui = fixture(null, true, async url => {
      if (url === 'live.html') return response(indexHTML);
      if (url.startsWith('skills.html?')) return response(guideHTML('skills').replace(marker, replacement));
      return response(guideHTML('start'));
    });
    ui.access.open = true;
    await ui.access.toggle();
    for (const name of ['start', 'skills']) {
      assert.match(ui[name + '-result'].textContent, /guide set/);
      assert.doesNotMatch(ui[name + '-result'].textContent, /-123456abcdef/);
    }
  }
});

test('wrong, incomplete and blocked pages never count as a successful read', async () => {
  const start = guideHTML('start');
  for (const [result, message] of [
    [response(start, 404), 'HTTP 404 · guide unavailable'],
    [response(start, 206), 'HTTP 206 · guide unavailable'],
    [response(start, 200, 'text/plain'), 'HTTP 200 · expected HTML'],
    [response(start.slice(0, -10)), 'HTTP 200 · unexpected or incomplete guide'],
    [response(start.replace('start-', 'skills-')), 'HTTP 200 · unexpected or incomplete guide'],
    [response(start.replace('before-closing', 'other')), 'HTTP 200 · unexpected or incomplete guide'],
    [response(guideHTML('skills')), 'HTTP 200 · unexpected or incomplete guide'],
    [new DOMException('timeout', 'TimeoutError'), 'timed out'],
    [new TypeError('network failure'), 'request failed']
  ]) {
    const ui = fixture(null, true, async url => {
      if (url === 'live.html') return response(indexHTML);
      if (url.startsWith('skills.html?')) return response(guideHTML('skills'));
      if (result instanceof Error) throw result;
      return result;
    });
    ui.access.open = true;
    await ui.access.toggle();
    assert.equal(ui['start-result'].textContent, 'start.html · ' + message);
    assert.equal(ui['skills-result'].textContent, 'skills.html · HTTP 200 · skills-123456abcdef');
  }
});

test('a late response cannot overwrite a more recent check', async () => {
  let finish;
  const delayed = new Promise(resolve => { finish = resolve; });
  let first = true;
  const ui = fixture(null, true, async url => first ? delayed :
    response(url === 'live.html' ? indexHTML : guideHTML(url.split('.')[0])));
  ui.access.open = true;
  const firstCheck = ui.access.toggle();
  first = false;
  ui.access.open = false;
  await ui.access.toggle();
  ui.access.open = true;
  await ui.access.toggle();
  finish(response('', 503));
  await firstCheck;
  assert.equal(ui['start-result'].textContent, 'start.html · HTTP 200 · start-123456abcdef');
});
