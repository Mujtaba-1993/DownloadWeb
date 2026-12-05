# OSINT tool shortlist (from OSINT4ALL directory, start.me/p/L1rEYQ/osint4all)

Use for authorized recon only: own brand/site, client engagement, or public business info. Never to profile private individuals.

## Username / handle footprint (brand or own handles)
- sherlock: `pip install sherlock-project; sherlock <handle>`. Handle exists on 400+ sites.
- maigret: `pip install maigret; maigret <handle>`. Same, plus profile report.
- socialscan: `pip install socialscan; socialscan <handle>`. Handle/email availability.
- social-analyzer, socid-extractor: parse profile pages into structured IDs.

## Search engines for footprint checks
- Google dorks: `site:target.com filetype:pdf`, `inurl:api`, `"target.com" -site:target.com`
- Yandex, Baidu, Ecosia, Ask: different indexes; cross-check hits.

## Business / company lookup (public records)
- 411, White Pages, 192 (UK), New Canada 411: business listings, phone, address.

## Deliberately excluded
- Fake SSN / driver's license / credit card / IMEI / ABA / SIN generators: fraud-enabling, not used.
- People-search sites (TruePeopleSearch, FastPeopleSearch, etc.): private-individual lookup, not used.
