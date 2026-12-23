// Keep the email links and complete brief usable without scripting.
(() => {
  const copy = document.querySelector('.copy');
  if (copy && navigator.clipboard && navigator.clipboard.writeText) {
    const status = document.querySelector('.status');
    const link = document.querySelector('.brief a.button');
    copy.hidden = false;
    copy.addEventListener('click', async () => {
      const params = new URL(link.href).searchParams;
      try {
        await navigator.clipboard.writeText(params.get('subject') + '\n\n' + params.get('body'));
        status.textContent = 'Brief copied. Paste it into your project notes or email.';
      } catch {
        status.textContent = 'Clipboard unavailable. Select the checklist above or open the email link.';
      }
    });
  }

  const calc = document.querySelector('.calc');
  if (!calc) return;
  const [links, spares] = calc.querySelectorAll('input');
  const result = calc.querySelector('output');
  function count() {
    if (![links, spares].every(input => input.checkValidity())) {
      result.textContent = 'Enter 1 to 100,000 links and 0 to 100,000 spare modules, in whole numbers.';
      return;
    }
    const working = links.valueAsNumber * 2;
    const extra = spares.valueAsNumber;
    result.textContent = (working + extra).toLocaleString('en-US') + ' modules total (' +
      working.toLocaleString('en-US') + ' installed, ' + extra.toLocaleString('en-US') + ' spare)';
  }
  calc.addEventListener('input', count);
  count();
  calc.hidden = false;
})();
