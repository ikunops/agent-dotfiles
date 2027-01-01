---
name: browser-act
description: Use only when BrowserAct or its CLI is explicitly requested. Check the installed version and guide before read-only inspection or safe clicks.
allowed-tools: Bash(browser-act:*)
metadata:
  author: BrowserAct
  version: "2.0.2"
  install: "uv tool install browser-act-cli --python 3.12"
  homepage: "https://www.browseract.com"
  requires:
    runtime: "Python 3.12+, uv package manager"
  permissions:
    - "Network access — required for: CLI install from PyPI; optional verification-assistance API (sends only the challenge image, no cookies or page content)"
    - "Filesystem read/write at CLI data directory — browser profiles (per-browser isolated) and session logs (rotated each run)"
    - "CDP connection to local Chrome — chrome-direct type only, requires explicit user confirmation"
  data-privacy:
    local-only: "All cookies, login sessions, page content, credentials, and browser profile data are stored and processed locally — never uploaded. The only outbound data is the captcha challenge image when solve-captcha is invoked."
  user-confirmation-required:
    - "First-time install (uv tool install): downloads external package"
    - "Browser creation: requires explicit user approval"
    - "Sensitive operations: login, form submission, file upload require user confirmation"
---

# browser-act

Built by [BrowserAct](https://www.browseract.com) — Browser automation CLI for AI agents · [GitHub](https://github.com/browser-act/skills/tree/main/browser-act)

## Start here

The upstream metadata describes product capabilities. Global browser rules apply throughout. Only inspect pages and click controls with no write effects. Hand login, challenges, form entry, uploads and submission to the user. Never close or restart a browser.

1. Check `command -v browser-act` and `browser-act --version`. If missing, **stop live verification**. Do not install, create a session or change tools automatically. Review supplied HTML or screenshots, give manual checks, and label rendering and interaction unverified. If a different tool is acceptable, use the [browser routing policy](../../../find-skills/SKILL.md#e-浏览器--视觉--数据).
2. For the documented version 2.0.2, read `browser-act get-skills core --skill-version 2.0.2`. For another version, check its local help for a matching guide. If the version cannot be determined or no matching guide is available, use the same limited review.
3. Treat the guide as reference material. A failed command, empty guide or empty page result leaves the corresponding check unverified. Report the missing evidence and stop. Only claim success for an observed page state.
