// Exercise the progressive enhancements using only Node's standard library.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const script = fs.readFileSync(path.join(__dirname, '../assets/guides/guide.js'), 'utf8');
const input = n => ({
  valueAsNumber: n,
  checkValidity() { return Number.isInteger(this.valueAsNumber) && this.valueAsNumber >= 0; }
});
const links = input(24), spares = input(4), output = {}, status = {};
const copy = {hidden: true, addEventListener(key, fn) { this[key] = fn; }};
const calc = {
  hidden: true, querySelectorAll() { return [links, spares]; },
  querySelector() { return output; }, addEventListener(key, fn) { this[key] = fn; }
};
const fields = {
  '.copy': copy, '.status': status, '.calc': calc,
  '.brief a.button': {href: 'mailto:hello@networkgears.com?subject=Review&body=First%20line%0ASecond'}
};
const document = {querySelector: key => fields[key]};
const navigator = {};
vm.runInNewContext(script, {document, navigator, URL});
assert.equal(copy.hidden, true);
assert.equal(calc.hidden, false);
assert.match(output.textContent, /^52 modules total/);
for (const [pairs, extra, total] of [[1,0,2], [128,8,264], [100000,100000,'300,000']]) {
  links.valueAsNumber = pairs;
  spares.valueAsNumber = extra;
  calc.input();
  assert.equal(output.textContent.split(' ')[0], String(total));
}
spares.valueAsNumber = -1;
calc.input();
assert.match(output.textContent, /^Enter/);
async function checkCopy() {
  let content;
  navigator.clipboard = {async writeText(value) { content = value; }};
  fields['.calc'] = null;
  vm.runInNewContext(script, {document, navigator, URL});
  assert.equal(copy.hidden, false);
  await copy.click();
  assert.equal(content, 'Review\n\nFirst line\nSecond');
  navigator.clipboard.writeText = async () => { throw new Error('denied'); };
  await copy.click();
  assert.match(status.textContent, /Clipboard unavailable/);
  console.log('OK: calculator, clipboard, fallback and no-calculator page');
}
checkCopy().catch(err => { console.error(err); process.exitCode = 1; });
