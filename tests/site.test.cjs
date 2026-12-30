/* Offline copy tests with a small DOM substitute. The source kit needs no browser or build step. */
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const read = file => fs.readFileSync(path.join(__dirname, '..', file), 'utf8');

function fixture(clipboard, selectionAvailable = true) {
  const elements = {
    copy: {hidden: true, addEventListener(type, cb) { this[type] = cb; }},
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
    navigator: {clipboard}
  });
  return {...elements, selected: () => selected};
}

test('the page exposes one prompt and a plain-text link without JavaScript', () => {
  const html = read('site/index.html');
  assert.equal(html.match(/<pre\b/g).length, 1);
  assert.match(html, /<pre id="prompt" tabindex="0">@@PROMPT@@<\/pre>/);
  assert.match(html, /href="chatgpt\.txt"/);
  assert.match(html, /href="start\.html"/);
  assert.match(html, /href="skills\.html"/);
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
