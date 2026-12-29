/* Offline event-handler tests with a small DOM substitute. No browser or network calls. */
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const read = file => fs.readFileSync(path.join(__dirname, '..', file), 'utf8');

const profiles = {
  full: 'chatgpt-full.txt', lite: 'chatgpt-lite.txt', dynamic: 'chatgpt-dynamic.txt',
  deep: 'unloop.txt', core: 'AGENTS.md'
};

function fixture(denied = false, protocol = 'https:', query = '') {
  function element(id) {
    return {
      id,
      addEventListener(type, cb) { this[type] = cb; },
      setAttribute(key, value) { this[key] = value; }
    };
  }
  const el = {};
  for (const id of ['copy', 'status', 'raw', 'starter', 'request', 'selector',
                    'chatgpt-setup', 'refresh-help', 'count']) el[id] = element(id);
  const modes = Object.entries(profiles).map(([mode, file]) => {
    el[mode] = element(mode);
    el[mode].textContent = read('docs/' + file);
    el[mode + '-help'] = element(mode + '-help');
    return {...element(), dataset: {mode, file}};
  });
  let selected, copied;
  const location = new URL(protocol + '//example.org/project/index.html' + query + '#install');
  const sandbox = {
    URL, location,
    document: {
      querySelectorAll: selector => selector === '[data-mode]' ? modes : [],
      getElementById: name => el[name],
      createRange: () => ({selectNodeContents(pane) {this.pane = pane;}})
    },
    window: {
      getSelection: () => ({removeAllRanges() {}, addRange(r) {selected = r.pane;}}),
      history: {replaceState(state, title, url) {location.href = url.href;}}
    },
    navigator: { clipboard: { async writeText(value) {
      if (denied) throw Error('unavailable');
      copied = value;
    }}}
  };
  vm.runInNewContext(read('docs/app.js'), sandbox);
  return {modes, el, location, selected: () => selected, copied: () => copied};
}

test('starts with Full and gives Custom instructions guidance after copying', async () => {
  const ui = fixture();
  assert.equal(ui.el.selector.hidden, false);
  assert.equal(ui.el.copy.hidden, false);
  assert.equal(ui.el.full.hidden, false);
  assert.equal(ui.el.raw.href, 'chatgpt-full.txt');
  assert.equal(ui.el.starter.hidden, true);
  await ui.el.copy.click();
  assert.equal(ui.copied(), read('docs/chatgpt-full.txt'));
  assert.match(ui.el.status.textContent, /Custom instructions/);
  assert.doesNotMatch(ui.el.status.textContent, /your task/);
});

test('only known profile links select a non-default prompt', async () => {
  for (const mode of [...Object.keys(profiles), 'unknown', '../README.md', 'constructor']) {
    const ui = fixture(false, 'https:', '?profile=' + mode);
    const file = Object.hasOwn(profiles, mode) ? profiles[mode] : profiles.full;
    assert.equal(ui.el.raw.href, file);
    await ui.el.copy.click();
    assert.equal(ui.copied(), read('docs/' + file));
  }
});

test('switches instructions, links, help and copy target together', async () => {
  const ui = fixture(false, 'https:', '?source=readme');
  for (const button of [...ui.modes.slice(1), ui.modes[0]]) {
    const mode = button.dataset.mode;
    const filename = profiles[mode];
    const prompt = read('docs/' + filename);
    const chatgpt = filename.startsWith('chatgpt-');
    button.click();
    for (const b of ui.modes) {
      assert.equal(b['aria-pressed'], String(b === button));
      assert.equal(ui.el[b.dataset.mode].hidden, b !== button);
      assert.equal(ui.el[b.dataset.mode + '-help'].hidden, b !== button);
    }
    assert.equal(ui.el.status.textContent, '');
    assert.equal(ui.el.raw.href, filename);
    assert.equal(ui.location.searchParams.get('profile'), mode);
    assert.equal(ui.location.searchParams.get('source'), 'readme');
    assert.equal(ui.location.hash, '#install');
    assert.equal(ui.el.count.textContent, [...prompt].length.toLocaleString('en-US') + ' characters');
    assert.equal(ui.el['chatgpt-setup'].hidden, !chatgpt);
    assert.equal(ui.el['refresh-help'].hidden, mode !== 'full' && mode !== 'dynamic');
    assert.equal(ui.el.starter.hidden, chatgpt);
    if (!chatgpt) {
      assert.ok(ui.el.request.textContent.includes('https://example.org/project/' + filename));
      assert.doesNotMatch(ui.el.request.textContent, /source=|profile=/);
    }
    await ui.el.copy.click();
    assert.equal(ui.copied(), prompt);
    assert.match(ui.el.status.textContent, /Copied/);
    assert.equal(ui.el.status.textContent.includes('Custom instructions'), chatgpt);
    assert.equal(ui.el.status.textContent.includes('your task'), mode === 'deep');
  }
});

test('local pages skip URL starters and do not rewrite file paths', () => {
  const ui = fixture(false, 'file:');
  for (const button of ui.modes) {
    button.click();
    assert.equal(ui.el.starter.hidden, true);
    assert.equal(ui.location.search, '');
  }
});

test('clipboard unavailable selects the visible prompt for manual copying', async () => {
  const ui = fixture(true);
  for (const button of ui.modes) {
    button.click();
    await ui.el.copy.click();
    assert.equal(ui.copied(), undefined);
    assert.equal(ui.selected(), ui.el[button.dataset.mode]);
    assert.match(ui.el.status.textContent, /selected/);
  }
});

test('changing profiles while copy is pending leaves the new prompt untouched', async () => {
  for (const denied of [true, false]) {
    const ui = fixture(denied);
    const pending = ui.el.copy.click();
    ui.modes[1].click();
    await pending;
    assert.equal(ui.el.status.textContent, '');
    assert.equal(ui.selected(), undefined);
  }
});
