<!-- One pull request adds or updates one claim. See CONTRIBUTING.md. -->

**Claim:** `claims/<id>.json`

**What changed:** new claim / new replication / new null result / new retraction / correction

**Sources added** (role, ref, and one line on why it has that role):

-

Checklist:

- [ ] `python3 tools/ledger_check.py --online claims` passes on my machine
- [ ] every number comes from a cited paper, and the summary and notes are in my own words
- [ ] `independent` is true only for sources that share no author with the claim paper
- [ ] this pull request changes nothing outside `claims/` (changes to the checker, tests or workflow are reviewed separately, line by line; see SECURITY.md)
