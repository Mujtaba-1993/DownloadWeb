---
name: osint4all
description: Free local versions of the OSINT4ALL toolkit (start.me/p/L1rEYQ/osint4all) - read or strip photo EXIF/GPS metadata, fake test identities, credit-card Luhn check and official sandbox test cards, and brand-handle availability across public sites via the WhatsMyName dataset. Use when the user sends that site, asks what a photo reveals, wants to scrub metadata before posting Al Nibras photos, needs dummy data to test a form, or wants to check a brand username on social sites.
---

# osint4all (local, free)

`python3 ~/tools/osint4all.py <command>`; no arguments prints the list.

| Need | Command |
|---|---|
| What does a photo reveal (camera, date, GPS + map link) | `exif photo.jpg` |
| Remove all metadata before posting (site photos carry GPS) | `strip photo.jpg [out.jpg]` |
| Dummy identity for form/CRM testing | `fakeid --n 3 [--seed 1]` |
| Validate a card number | `luhn 4242424242424242` |
| Public sandbox test card (Stripe-style) | `testcard visa|mastercard|amex` |
| Is a brand handle free on social/video/shop sites | `handle albrasaluminum [--all]` |

Notes:
- `exif` and `strip` run locally; nothing is uploaded. Run `strip` on every job-site photo before publishing: phone photos usually embed exact GPS.
- `handle` uses the public WhatsMyName JSON (GitHub) and probes each site. `free` is a hint only: confirm in the app. `--all` checks all ~690 sites (slow).
- `fakeid` data is invented; the phone number is random, so never call or message it.
- Deliberately not built: public SMS inboxes (used to dodge phone verification) and username hunting on private people. Use `handle` for own or brand names only.
- The start.me page itself is just a bookmark collection of hundreds of external tools; the reel highlights EXIF viewer, fake name generator, card tools, SMS inboxes and WhatsMyName.
