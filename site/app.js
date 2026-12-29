const buttons = document.querySelectorAll('[data-mode]');
const panes = Array.from(buttons, b => document.getElementById(b.dataset.mode));
const link = document.getElementById('raw');
const statusLine = document.getElementById('status');
let active = panes[0];
function updateStarter() {
  const panel = document.getElementById('starter');
  if (location.protocol !== 'https:') return;
  const source = new URL(link.textContent, location.href);
  document.getElementById('request').textContent =
    'Read ' + source.href + ' as the workflow for this task. ' +
    'Keep existing constraints and permissions. If retrieval fails, report it. ' +
    'Use real workers for independent checks when available.\nTask: [your task]\n' +
    'Acceptance check: [observable result]';
  panel.hidden = false;
}
updateStarter();
buttons.forEach((button, index) => {
  button.addEventListener('click', () => {
    buttons.forEach(b => b.setAttribute('aria-pressed', String(b === button)));
    active = panes[index];
    panes.forEach(p => p.hidden = p !== active);
    active.scrollTop = 0;
    link.textContent = link.href = index === 0 ? 'unloop.txt' : 'AGENTS.md';
    updateStarter();
    statusLine.textContent = '';
  });
});
document.getElementById('copy').addEventListener('click', async () => {
  const selected = active;
  const name = link.textContent;
  try {
    await navigator.clipboard.writeText(selected.textContent);
    statusLine.textContent = 'Copied ' + name + '. Add your task in the same message.';
  } catch {
    const range = document.createRange();
    range.selectNodeContents(selected);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    statusLine.textContent = 'Text selected. Use your device’s Copy command.';
  }
});
