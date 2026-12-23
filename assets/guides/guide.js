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
})();
