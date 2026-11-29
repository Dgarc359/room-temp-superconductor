<!-- One pull request adds or updates one claim, prediction or extraction. See CONTRIBUTING.md. -->

**File:** `claims/<id>.json`, `predictions/<id>.json` or `extractions/<paper>/<you>.json`

**What changed:** new claim / new prediction / new extraction / new replication / new null result / new retraction / correction

**Sources added** (role, ref, and one line on why it has that role):

-

Checklist:

- [ ] `python3 tools/ledger_check.py --online` passes on my machine
- [ ] every number comes from a cited paper, and the summary and notes are in my own words
- [ ] `independent` is true only for sources that share no author with the claim or prediction paper
- [ ] this pull request changes nothing outside `claims/`, `predictions/` and `extractions/` (changes to the checker, tests or workflow are reviewed separately, line by line; see SECURITY.md)
