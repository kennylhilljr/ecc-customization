# {{NAME}} test plan

The test plan owns the acceptance test ids. Write each id first in the docstring of the test that implements it, for example `"""AT-001: rejects an unknown key."""`.

## 1. Approach

Say which kinds of test exist (unit, integration, end to end), how they run (`{{TEST_CMD}}`, gate `{{GATE_CMD}}`), and what stays out of automated tests.

## 2. Acceptance tests

Every `REQ-` id in the specification maps to at least one row. Every `AT-` id here appears in exactly one test docstring.

| Id | Requirement | Setup | Action | Expected result |
| --- | --- | --- | --- | --- |
| AT-001 | REQ-001 | Starting state | What the test does | What it must observe |
| AT-002 | REQ-002 | Starting state | What the test does | What it must observe |

## 3. Coverage

`ecc spec-lint` (the `spec-lint` command of `lib/ecctools.py` in ecc-customization) lists requirements with no plan row, acceptance test ids with no test, and tests that name an id this plan does not define.
