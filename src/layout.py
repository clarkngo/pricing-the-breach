"""Shared page chrome for the docs/ site: head, nav, footer."""
import html

CFP_URL = "https://www.ncyte.net/resources/events/cyad-summit-cybersecurity-across-disciplines/cyad-call-for-proposals"
SCHED_URL = "https://cfp.sched.com/speaker/jG4hhTWemC/event"
REPO_URL = "https://github.com/clarkngo/pricing-the-breach"

# Brand mark: a price line that breaks downward at a dashed "filing" line.
MARK = """<svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="15" fill="none" stroke="rgba(236,230,216,.25)"/>
<path d="M5 13 L10 12 L14 14 L16 12.5" fill="none" stroke="#ece6d8" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M16 12.5 L19 19 L23 20 L27 19" fill="none" stroke="#ffb547" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
<line x1="16" y1="6" x2="16" y2="26" stroke="#ffb547" stroke-width="1" stroke-dasharray="2 2"/></svg>"""

FAVICON = ("data:image/svg+xml," + html.escape(
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='8' fill='%2307060d'/>"
    "<path d='M5 13 L10 12 L14 14 L16 12.5' fill='none' stroke='%23ece6d8' stroke-width='2.2' stroke-linecap='round'/>"
    "<path d='M16 12.5 L19 19 L23 20 L27 19' fill='none' stroke='%23ffb547' stroke-width='2.2' stroke-linecap='round'/></svg>",
    quote=True))


def head(title, description):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description, quote=True)}">
<meta property="og:title" content="{html.escape(title, quote=True)}">
<meta property="og:description" content="{html.escape(description, quote=True)}">
<meta name="theme-color" content="#07060d">
<link rel="icon" href="{FAVICON}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,300..700;1,9..144,300..700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/site.css">
</head><body>
<div class="aurora" aria-hidden="true"></div><div class="grain" aria-hidden="true"></div><div class="progress" aria-hidden="true"></div>
"""


def nav(current):
    def link(href, label, key):
        cur = ' aria-current="page"' if key == current else ""
        return f'<a href="{href}"{cur}>{label}</a>'
    return f"""<nav class="nav" aria-label="Site">
<a class="brand" href="index.html">{MARK}<span>Pricing <em>the Breach</em></span></a>
<div class="nav-links">{link("index.html", "The study", "study")}{link("sectors.html", "16 sectors", "sectors")}
<a href="{CFP_URL}" target="_blank" rel="noopener">CyAD 2027 CFP ↗</a><a href="{REPO_URL}" target="_blank" rel="noopener">Code ↗</a></div>
</nav>
"""


def footer(updated):
    return f"""<footer class="footer"><div class="wrap">
<div class="big">Disclosed, priced, <em>forgotten?</em></div>
<div>Research preview for the NCyTE Center's CyAD 2027 Summit · June 22–24, 2027 · northern California<br>
Updated {updated}. Not investment advice.</div>
<nav aria-label="Footer"><a href="index.html">The study</a><a href="sectors.html">16-sector primer</a>
<a href="{CFP_URL}" target="_blank" rel="noopener">Call for Proposals ↗</a>
<a href="{SCHED_URL}" target="_blank" rel="noopener">Submission portal ↗</a>
<a href="{REPO_URL}" target="_blank" rel="noopener">GitHub ↗</a></nav>
</div></footer>
<script src="assets/site.js" defer></script>
</body></html>"""
