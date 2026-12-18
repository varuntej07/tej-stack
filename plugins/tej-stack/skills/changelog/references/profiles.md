# Product profiles: how much to say, and in what unit

The line rules in [house-style.md](house-style.md) hold for every product. What changes by product is the detail level (every change or highlights), the unit (one line, or a headline with a short paragraph) and what each line must state (config names, plans, rollout). Pick the profile from evidence in the repo, say which one you picked and why in one line, and let the user override it.

Patterns below come from reading public changelogs of developer tools, desktop utilities, AI assistants, B2B SaaS and mass-market mobile apps in December 2026.

## How to detect the profile

| Signal in the repo | Points to |
| --- | --- |
| A `bin` entry, CLI parser, published package (`npm`, PyPI, crates), public API or SDK, settings or env vars users set | Developer tool |
| Desktop app (Tauri, Electron, native) or browser extension, with shortcuts, settings pages and several platforms | Desktop utility |
| Plan or entitlement checks, credits, admin roles, staged rollouts, feature flags by region | Plan-gated product (add its rules to the base profile) |
| Mobile app with a store listing (`pubspec.yaml`, `Info.plist`, `build.gradle`) | Store notes (a second output, never the only one if a changelog file exists) |
| Password, payment, health or security-sensitive data | Trust-sensitive (add its rules) |
| Web app for teams with workspaces and integrations | Team SaaS |

A product can match several rows. A desktop assistant with paid plans and a phone app is Desktop utility + Plan-gated, with Store notes for the phone.

## Profiles

### Developer tool (CLI, SDK, API, library)

- **Detail:** every user-visible change, including small fixes. Readers configure and script the tool; an unlisted behavior change breaks their setup.
- **Unit:** one flat line per change, verb first, no headlines.
- **Must state:** the exact command, flag, setting or env var in backticks; `(breaking)`; `(regression in X.Y.Z)`; how to opt out; deprecation dates.
- **Order:** Added, Fixed, Improved, Changed, Removed, then per-surface groups (`[IDE]`, `Windows:`).
- **Volume:** 20 to 150 lines per release is normal.

### Desktop utility (consumer or prosumer desktop app)

- **Detail:** every change a user can notice; fold invisible internal fixes into nothing, not into "bug fixes".
- **Unit:** grouped New / Improved / Fixed, each item a short area label and one sentence. A big release may open with one plain paragraph on its headline feature.
- **Must state:** platform for anything not on all platforms, the settings path to find a new option (`Settings > Writing`), the shortcut by its rebindable name.
- **Volume:** 5 to 30 items.

### Plan-gated product (adds to any profile)

- **Must state:** which plans get it (`on Pro and Max`), rollout stage (`rolling out over the next week`, `beta`), region limits, credit or usage cost when it changed.
- Never imply a feature is available to everyone when a gate exists.

### Team SaaS (web app for teams)

- **Detail:** headline features as a short paragraph each; small changes as one-line bullets grouped by product area (Projects, Integrations, API, Mobile).
- **Must state:** admin-only settings, workspace-level effects, API changes in their own group.
- **Volume:** 1 to 3 headline features plus 10 to 40 bullets.

### Trust-sensitive (adds to any profile)

- **Detail:** every fix, including security and accessibility fixes. Security fixes name the class of issue without an exploit recipe and say `Updating is recommended`.
- Never hide a security fix behind "general improvements".

### Store notes (App Store, Google Play)

- **Detail:** highlights only, 2 to 5 bullets, the biggest change first.
- **Limits:** Google Play 500 characters per language; App Store "What's New" 4,000 characters, but only the first lines show before "more".
- **Must state:** only features that run on that platform; plan names if gated.
- `Bug fixes and improvements` alone is allowed only for a release with nothing user-visible, never as filler after real items.

## Patterns to avoid, seen in the wild

- **Whimsy instead of facts:** "we tweaked some things too small to notice". The reader cannot tell if their bug was fixed.
- **"Dozens of bug fixes"** with none named.
- **Blog posts as the only changelog:** a hero image and three paragraphs per feature, and no list of fixes anywhere.
- **Ticket and PR numbers on every line** in a consumer product. Useful to the team, noise to the user.
- **Feature-only changelogs** that never admit a fix. Users stop trusting them.
