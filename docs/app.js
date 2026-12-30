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
