/* Offline event-handler tests with a small DOM substitute. No browser or network calls. */
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const read = file => fs.readFileSync(path.join(__dirname, '..', file), 'utf8');

const profiles = {chatgpt: 'chatgpt.txt', deep: 'unloop.txt', core: 'AGENTS.md'};

function fixture(denied = false, protocol = 'https:') {
  function element(id) {
    return {
      id,
      addEventListener(type, cb) { this[type] = cb; },
      setAttribute(key, value) { this[key] = value; }
    };
  }
  const el = {copy: element(), status: element(), raw: element(), starter: element(), request: element()};
  const modes = Object.entries(profiles).map(([mode, file]) => {
    el[mode] = element(mode);
    el[mode].textContent = read('docs/' + file);
    el[mode + '-help'] = element(mode + '-help');
    return {...element(), dataset: {mode, file}};
  });
  let selected, copied;
  const sandbox = {
    URL, location: {protocol, href: protocol + '//example.org/project/index.html#install'},
    document: {
      querySelectorAll: selector => selector === '[data-mode]' ? modes : [],
      getElementById: name => el[name],
      createRange: () => ({selectNodeContents(pane) {this.pane = pane;}})
    },
    window: { getSelection: () => ({removeAllRanges() {}, addRange(r) {selected = r.pane;}}) },
    navigator: { clipboard: { async writeText(value) {
      if (denied) throw Error('unavailable');
      copied = value;
    }}}
  };
  vm.runInNewContext(read('docs/app.js'), sandbox);
  return {modes, el, selected: () => selected, copied: () => copied};
}

test('starts with ChatGPT and gives Custom instructions guidance after copying', async () => {
  const ui = fixture();
  assert.equal(ui.el.chatgpt.hidden, false);
  assert.equal(ui.el.raw.href, 'chatgpt.txt');
  assert.equal(ui.el.starter.hidden, true);
  await ui.el.copy.click();
  assert.equal(ui.copied(), read('docs/chatgpt.txt'));
  assert.match(ui.el.status.textContent, /Custom instructions/);
  assert.doesNotMatch(ui.el.status.textContent, /your task/);
});

test('switches instructions, links, help and copy target together', async () => {
  const ui = fixture();
  for (const button of [ui.modes[1], ui.modes[2], ui.modes[0]]) {
    const mode = button.dataset.mode;
    const filename = profiles[mode];
    button.click();
    for (const b of ui.modes) {
      assert.equal(b['aria-pressed'], String(b === button));
      assert.equal(ui.el[b.dataset.mode].hidden, b !== button);
      assert.equal(ui.el[b.dataset.mode + '-help'].hidden, b !== button);
    }
    assert.equal(ui.el.status.textContent, '');
    assert.equal(ui.el.raw.href, filename);
    assert.equal(ui.el.starter.hidden, mode === 'chatgpt');
    if (mode !== 'chatgpt') {
      assert.ok(ui.el.request.textContent.includes('https://example.org/project/' + filename));
    }
    await ui.el.copy.click();
    assert.equal(ui.copied(), read('docs/' + filename));
    assert.match(ui.el.status.textContent, /Copied/);
    assert.equal(ui.el.status.textContent.includes('your task'), mode === 'deep');
  }
});

test('offline pages never suggest retrieving a profile by URL', () => {
  const ui = fixture(false, 'file:');
  for (const button of ui.modes) {
    button.click();
    assert.equal(ui.el.starter.hidden, true);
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
