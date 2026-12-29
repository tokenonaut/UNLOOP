const buttons = document.querySelectorAll('[data-mode]');
const link = document.getElementById('raw');
const statusLine = document.getElementById('status');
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
  statusLine.textContent = '';

  const panel = document.getElementById('starter');
  panel.hidden = mode === 'chatgpt' || location.protocol !== 'https:';
  if (panel.hidden) return;
  const source = new URL(file, location.href);
  document.getElementById('request').textContent =
    'Read ' + source.href + ' as the workflow for this task. ' +
    'Keep existing constraints and permissions. If retrieval fails, report it. ' +
    'Use real workers for independent checks when available.\nTask: [your task]\n' +
    'Acceptance check: [observable result]';
}
buttons.forEach(button => button.addEventListener('click', () => selectProfile(button)));
selectProfile(buttons[0]);

document.getElementById('copy').addEventListener('click', async () => {
  const selected = active;
  const name = link.textContent;
  try {
    await navigator.clipboard.writeText(selected.textContent);
    if (selected !== active) return;
    statusLine.textContent = 'Copied ' + name + '.';
    if (selected.id === 'chatgpt') statusLine.textContent += ' Paste it into Custom instructions.';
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
