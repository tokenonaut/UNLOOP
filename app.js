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

async function checkGuide(name, title, lastSection) {
  let status = '';
  try {
    const url = document.getElementById(name + '-link').getAttribute('href');
    const response = await fetch(url, {
      mode: 'same-origin', cache: 'no-store', credentials: 'omit',
      redirect: 'error', referrerPolicy: 'no-referrer', signal: AbortSignal.timeout(10000)
    });
    status = 'HTTP ' + response.status + ' · ';
    if (response.status !== 200) return status + 'guide unavailable';
    if (!/^text\/html(?:;|$)/i.test(response.headers.get('content-type'))) {
      return status + 'expected HTML';
    }
    const body = await response.text();
    const revision = body.match(/<p class="note">Guide revision <code>([a-z]+-[a-f0-9]{12})<\/code><\/p>\s*<\/article>\s*<\/main>\s*<\/body>\s*<\/html>\s*$/);
    if (!body.includes('>' + title + '</h1>') || !body.includes('id="' + lastSection + '"')
        || !revision || !revision[1].startsWith(name + '-')) {
      return status + 'unexpected or incomplete guide';
    }
    return status + revision[1];
  } catch (error) {
    return status + (error.name === 'TimeoutError' ? 'timed out' : 'request failed');
  }
}

access.addEventListener('toggle', async () => {
  const current = ++checkNumber;
  if (!access.open) return;
  const guides = [
    ['start', 'Unloop instructions', 'before-closing'],
    ['skills', 'Unloop orchestration', 'unloop_verifier']
  ];
  await Promise.all(guides.map(async ([name, title, lastSection]) => {
    const output = document.getElementById(name + '-result');
    const label = name + '.html · ';
    output.textContent = label + 'checking…';
    const result = await checkGuide(name, title, lastSection);
    if (current === checkNumber) output.textContent = label + result;
  }));
});
access.hidden = false;
