# HTML PRD skill

Write a product requirements document that reviewers can read and operate offline. The phone shows the product. The adjacent dark panel contains the specification. External conditions such as connectivity appear beside the relevant screen.

[中文技能说明](SKILL.md) · [Open the starter](assets/template.html) · [Reading-list example](examples/reading-list.html)

## Try it

Open either HTML file from a local checkout. On the GitHub file page, use **Download raw file** and open the downloaded file in a browser. The starter lets you change a reading preference. In the example, save an article to a list, create a list, or switch the network off and retry. Both files include their own styles and scripts.

## Use the skill

Copy the entire `skills/box-prd-html` directory into your agent's skills directory, or work directly in it. Ask the agent to create an HTML PRD for your feature, keep reused screens playable and show what changes in the adjacent specification. Write the deliverable in your audience's language.

From this directory, make a working copy and edit its product markup and business behavior. Python 3.9 or newer can rebuild and check the single-file result.

```sh
cp assets/template.src.html my-feature.src.html
python3 scripts/prd.py build my-feature.src.html
python3 scripts/prd.py check my-feature.html
```

To check a revision, add `--previous previous.html` to the last command. For browser-based checks, install Playwright for Python and the engine you intend to use. Then run, for example, `python3 scripts/check_browser.py my-feature.html --browser chromium`. Building and static checks use the Python standard library.

For a clean editing copy, use the [starter source](assets/template.src.html) or [example source](examples/reading-list.src.html). The built files can also be used as input. Customize the shared review chrome in `assets/review.css` and `assets/review.js`, then rebuild. Product-specific styling, text and logic stay in the source HTML. [Markup and navigation](references/format.md)

The examples use original, fictional product content. [MIT license](LICENSE)
