# Network Gears text references

GitHub Pages builds the sitemap and both text references on each deployment with Jekyll. Both root text files use the templates in `_includes/`.

## Keeping the text references current

Edit the HTML and push as usual. GitHub Pages renders [the index](https://networkgears.com/llms.txt) and [the full reference](https://networkgears.com/llms-full.txt) from the same commit. The repository contains templates. View the published URLs to read the output. Keep the default Pages Jekyll build enabled.

- The index uses the homepage introduction, location, review, contact address, section links and guide titles. The full reference also includes the service descriptions, FAQs, bullet points and engagement summaries.
- For a new guide, follow the existing static `services/<slug>/index.html` structure. Use a URL-safe path, a `<main>` with an `<h1>`, and headings and paragraphs for the text. Include the `rel="describedby"` link to `/llms.txt`. Maintain the homepage navigation when adding or removing a page. The sitemap discovers static HTML pages automatically and skips the 404 page and pages marked `noindex`.
- Give new homepage sections an `id` and a `kicker` or `h2`. Use the engagement buttons' `data-summary` attributes for the descriptions shared with the interactive tabs. Keep client-side scripts and configuration out of the editorial text. Update the includes and check the rendered files when changing the HTML structure.
- To preview locally with Jekyll 3.10 installed, run `jekyll build` followed by `python3 _tests/check_llms.py`. When GitHub metadata is unavailable, a local build uses the revision label `local`.
- After Pages finishes deploying, run `python3 _tests/check_llms.py --live` from the same commit. This checks all three URLs, compares their revision with the first 12 characters of `git rev-parse HEAD`, and checks the content and links against the checkout. Never commit the generated `_site/` directory.

## Service guides and search discovery

The HTML under `services/` is the source. The seven detailed guides use shared CSS, progressive enhancements and SVG illustrations under `assets/guides/`. No bundler or JavaScript runtime is required to publish the site. Edit text and the associated JSON-LD in the HTML together. Keep the homepage directory, relevant cross-links, canonical URL, metadata, heading and email brief in sync. Keep pricing, customer identities, identifiers, and private source materials out of published examples.

Run the following checks from the repository root with Python 3.9+ and Node.js 18+.

```sh
python3 _tests/check_guides.py
node _tests/check_guides.cjs
```

The Python check covers static links, fragment targets, homepage tab and panel pairs, robots permissions, structured data and local assets. It also verifies that email links use the company address and that each project draft includes the fields displayed on its page. The JavaScript check covers the email brief, the optional clipboard button and its fallback. Run the Jekyll and text reference checks above for sitemap and generated text coverage. The live test checks the published revision after deployment. Search engine indexing must be checked separately in a verified webmaster account.

## Published page checks and indexing notifications

On a relevant push to main, the site discovery workflow runs the static checks and waits for the matching Pages release. It verifies the live sitemap, robots policy, public ownership file and both text references. A failed check stops notification. It sends only changed, published HTML URLs to [IndexNow](https://www.indexnow.org/documentation). The first deployment of the public `indexnow.txt` ownership file submits all current homepage and guide URLs. No account tokens are used. The file is public by design. Leave it unchanged between releases.

Run `python3 _tests/test_discovery.py` for the offline tests. Check the release log for the real submission response. HTTP 202 indicates pending verification. Acceptance does not establish indexing or placement. The site deploys independently of these checks.
