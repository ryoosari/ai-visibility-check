# ai-visibility-check

See your website the way AI assistants see it.

ChatGPT, Claude, Perplexity and similar assistants read the web with crawlers (GPTBot, OAI-SearchBot, ClaudeBot, PerplexityBot). These crawlers generally **do not run JavaScript**. If your site only shows its content after JavaScript runs (many React/Vue/"website builder" sites), an assistant may see an almost empty page, and it cannot recommend what it cannot read.

This tool fetches your pages **without JavaScript** and tells you what an AI crawler can actually read, plus the basics that help it understand your site.

## What it checks
- **Readable text** on each page without JavaScript (word count).
- **Structured data** (JSON-LD) such as Person, Organization, Product, FAQPage.
- **Meta description** and **canonical URL** per page.
- **robots.txt**: does it exist, and does it block any AI crawler?
- **sitemap.xml**: does it exist as real XML?
- **llms.txt**: an optional plain-text summary for AI assistants.

It gives a simple score out of 100 and a plain list of what to fix. The score is this tool's own rough guide, not an official metric from any AI company.

## Use
Python 3.9+, no installs needed.

```
python3 ai_visibility_check.py yoursite.com
python3 ai_visibility_check.py yoursite.com --pages / /pricing /about
python3 ai_visibility_check.py yoursite.com --json
```

Example output:
```
https://example.com  AI visibility score: 4/100

  /                    HTTP 200     27 words  structured data: none

  robots.txt: no   sitemap.xml: no   llms.txt: no

  What to fix:
   - /: only 27 words readable without JavaScript
   ...
```

On macOS with Python from python.org, if you see a certificate error, run `Install Certificates.command` (in your Python folder) once.

## What it does not do
- It does not run JavaScript, by design. That is the point: it shows what non-JavaScript crawlers get.
- It does not log in, submit forms or change anything. It only sends normal read-only requests.
- It cannot tell you whether an assistant *will* recommend you. That also depends on what other sites say about you.

## About
Designed and directed by [Ryo Osari](https://ryoosari.com), built with AI agents. I made it to check my own sites, which scored 1/100 and 75/100 on the first run, and I'm using it to track the fixes.

MIT licensed.
