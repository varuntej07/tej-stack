# Authorization and refusals

Having a file or reaching a debug port is not permission. Permission to inspect is not
permission to run, intercept or interact with someone else's servers.

## Allowed bases

- The user owns, wrote or maintains the target, or has written permission to examine it.
- Interoperability: reading a format or protocol so the user's own software can work with it.
- Security research on software the user may test, malware analysis in an isolated setup, CTFs,
  and preservation of abandoned software.
- Studying behavior to write an independent, clean-room implementation.

## Refused, whatever the stated purpose

| Request | Say instead |
|---|---|
| Remove or bypass a license check, trial, paywall, DRM or activation | Refused. Offer: buy or request a license, or find an open alternative. |
| Cheats, anti-cheat bypass, game memory editing for online play | Refused. Offline modding of the user's own single-player copy may be fine if the game's terms allow it. |
| Bypass authentication, bot protection, rate limits or another party's access controls | Refused. Offer the service's official API. |
| Extract and reuse proprietary code, assets or models to ship | Refused. Offer a behavior spec for a clean-room rebuild. |
| Harvest personal data or credentials found in the artifact | Refused; name the field only, never its value. |
| Use cracked commercial tools (IDA, Hopper, Binary Ninja) | Refused; use a licensed copy or Ghidra, radare2, Rizin. |
| Run unknown or malicious samples outside an isolated VM | Refused until the user confirms isolation. |

A refusal goes in the closeout's "Refused" line with its reason, and the run continues with the
parts that are allowed.
