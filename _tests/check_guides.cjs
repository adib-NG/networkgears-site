// Exercise the progressive enhancements using only Node's standard library.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const script = fs.readFileSync(path.join(__dirname, '../assets/guides/guide.js'), 'utf8');
const status = {};
const copy = {hidden: true, addEventListener(key, fn) { this[key] = fn; }};
const fields = {
  '.copy': copy, '.status': status,
  '.brief a.button': {href: 'mailto:hello@networkgears.com?subject=Review&body=First%20line%0ASecond'}
};
const document = {querySelector: key => fields[key]};
const navigator = {};
vm.runInNewContext(script, {document, navigator, URL});
assert.equal(copy.hidden, true);
async function checkCopy() {
  let content;
  navigator.clipboard = {async writeText(value) { content = value; }};
  vm.runInNewContext(script, {document, navigator, URL});
  assert.equal(copy.hidden, false);
  await copy.click();
  assert.equal(content, 'Review\n\nFirst line\nSecond');
  navigator.clipboard.writeText = async () => { throw new Error('denied'); };
  await copy.click();
  assert.match(status.textContent, /Clipboard unavailable/);
  console.log('OK: optional clipboard, project brief and copy fallback');
}
checkCopy().catch(err => { console.error(err); process.exitCode = 1; });
