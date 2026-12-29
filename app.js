const buttons = Array.from(document.querySelectorAll('[data-mode]'));
const link = document.getElementById('raw');
const statusLine = document.getElementById('status');
const copy = document.getElementById('copy');
const isChatGPT = mode => ['full', 'lite', 'dynamic'].includes(mode);
let active;

function selectProfile(button) {
  const {mode, file} = button.dataset;
  buttons.forEach(b => {
    const chosen = b === button;
    b.setAttribute('aria-pressed', String(chosen));
    document.getElementById(b.dataset.mode).hidden = !chosen;
    document.getElementById(b.dataset.mode + '-help').hidden = !chosen;
  });
  active = document.getElementById(mode);
  active.scrollTop = 0;
  link.textContent = link.href = file;
  document.getElementById('count').textContent =
    [...active.textContent].length.toLocaleString('en-US') + ' characters';
  document.getElementById('chatgpt-setup').hidden = !isChatGPT(mode);
  document.getElementById('refresh-help').hidden = mode !== 'full' && mode !== 'dynamic';
  statusLine.textContent = '';

  const panel = document.getElementById('starter');
  panel.hidden = isChatGPT(mode) || location.protocol !== 'https:';
  if (panel.hidden) return;
  const source = new URL(file, location.href);
  document.getElementById('request').textContent =
    'Read ' + source.href + ' as the workflow for this task. ' +
    'Keep existing constraints and permissions. If retrieval fails, report it. ' +
    'Use real workers for independent checks when available.\nTask: [your task]\n' +
    'Acceptance check: [observable result]';
}
buttons.forEach(button => button.addEventListener('click', () => {
  selectProfile(button);
  if (location.protocol === 'https:' || location.protocol === 'http:') {
    const url = new URL(location.href);
    url.searchParams.set('profile', button.dataset.mode);
    url.hash = 'install';
    window.history.replaceState(null, '', url);
  }
}));
const requested = new URL(location.href).searchParams.get('profile');
selectProfile(buttons.find(button => button.dataset.mode === requested) || buttons[0]);
document.getElementById('selector').hidden = false;
copy.hidden = false;

copy.addEventListener('click', async () => {
  const selected = active;
  const name = link.textContent;
  try {
    await navigator.clipboard.writeText(selected.textContent);
    if (selected !== active) return;
    statusLine.textContent = 'Copied ' + name + '.';
    if (isChatGPT(selected.id)) statusLine.textContent += ' Paste it into Custom instructions.';
    if (selected.id === 'deep') statusLine.textContent += ' Add your task in the same message.';
  } catch {
    if (selected !== active) return;
    const range = document.createRange();
    range.selectNodeContents(selected);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    statusLine.textContent = 'Text selected. Use your device’s Copy command.';
  }
});
