# Mauritius identifier claim audit

This tool compares selected documentation statements about the Mauritian national identifier with static Python call evidence. It does not execute the inspected project or establish whether an identifier belongs to a real person. Install with `python3 -m pip install .` or run from source:

```sh
PYTHONPATH=src python3 -m mu_nid_validation_claim_audit audit /path/to/project --json
```

The scanner reads the root README and Markdown under docs, excluding fenced blocks. It recognizes fixed wordings; other phrasing and context can be missed. Negative matches take precedence over overlapping positive matches. Calls to `validate` or `is_valid` in `stdnum.mu.nid` and selected generic methods count as evidence; imports alone do not. Calls only in tests reduce a missing-production finding to MEDIUM. Examples, fixtures and documentation source files do not count. Static name resolution cannot prove a call executes or that a generic method checks the intended identifier. Review findings manually.

Example statements and finding identifiers:

```text
validate nid number
no nid validation
documented-mu-nid-validation-claim-false
documented-no-mu-nid-validation-claim-false
```

`--ignore` suppresses comma-separated finding identifiers and may be repeated. `--fail-on` takes comma-separated finding identifiers. Exit status is 0 for no findings, 2 for findings, and 1 for errors or a finding selected by `--fail-on`. `--verbose` prints diagnostics; with JSON these go to stderr.

In python-stdnum 2.2, the identifier has 14 alphanumeric characters: the first letter of the surname at birth, a six-digit DDMMYY birth date, a six-digit unique identifier, and a check character. Checks run in order: LENGTH, FORMAT, CHECKSUM, COMPONENT. The format pattern is `^[A-Z][0-9]+[0-9A-Z]$`; the date must be real and its year is 2000 plus YY. The checksum uses the alphabet 0–9 and A–Z and a weighted sum of the first 13 characters with weights 14 down to 2. The check character is the alphabet character at index `(17 - sum) mod 17`, and is therefore a digit or A–G. Compaction removes spaces anywhere, uppercases and trims the ends; hyphens are retained. The module provides `validate`, `is_valid`, `compact`, `clean` and `calc_check_digit`, but no `format`. This scanner does not reimplement these rules.

Run tests with `python3 -m unittest discover -s tests -v`. Upstream tests skip when python-stdnum is unavailable. The package requires Python 3.9 or newer and has no runtime dependencies.
