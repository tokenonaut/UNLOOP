/* Offline event-handler tests with a small DOM substitute. No browser or network calls. */
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const read = file => fs.readFileSync(path.join(__dirname, '..', file), 'utf8');

function fixture(denied = false) {
  function element(mode) {
    return {
      dataset: {mode},
      addEventListener(type, cb) { this[type] = cb; },
      setAttribute(key, value) { this[key] = value; }
    };
  }
  const modes = [element('deep'), element('core')];
  const el = {deep: element(), core: element(), copy: element(), status: element(), raw: element(), starter: element(), request: element()};
  el.raw.textContent = 'unloop.txt';
  el.core.textContent = read('docs/AGENTS.md');
  el.deep.textContent = read('docs/unloop.txt');
  let selected, copied;
  const sandbox = {
    URL, location: {protocol: 'https:', href: 'https://example.org/project/index.html#install'},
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

test('switches modes, links to the right file and copies the corresponding body', async () => {
  const ui = fixture();
  for (const [index, filename] of [[1, 'AGENTS.md'], [0, 'unloop.txt']]) {
    const button = ui.modes[index];
    button.click();
    assert.equal(button['aria-pressed'], 'true');
    assert.equal(ui.el[button.dataset.mode].hidden, false);
    assert.equal(ui.el[ui.modes[1-index].dataset.mode].hidden, true);
    assert.equal(ui.el.raw.href, filename);
    assert.ok(ui.el.request.textContent.includes('https://example.org/project/' + filename));
    await ui.el.copy.click();
    assert.equal(ui.copied(), read('docs/' + filename));
    assert.match(ui.el.status.textContent, /Copied/);
  }
});

test('clipboard unavailable selects the visible playbook for manual copying', async () => {
  const ui = fixture(true);
  ui.modes[1].click();
  await ui.el.copy.click();
  assert.equal(ui.copied(), undefined);
  assert.equal(ui.selected(), ui.el.core);
  assert.match(ui.el.status.textContent, /selected/);
});
