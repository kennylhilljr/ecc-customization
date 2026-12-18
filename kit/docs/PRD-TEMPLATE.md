# {{NAME}} product requirements

The PRD says why. The specification says what the code does.

## 1. Problem

Who has the problem, what they do today, and what it costs them. Use facts you can check; mark anything you are guessing.

## 2. Goals and non goals

Goals are outcomes someone can measure. Non goals are things this version leaves out on purpose.

| # | Goal | How it is measured |
| --- | --- | --- |
| G-1 | One outcome | One number or yes/no check |

## 3. Users and use cases

One short paragraph per user, then the cases they need.

## 4. Requirements

Each product requirement uses an id of the form `REQ-NNN` that also appears in the specification. Plan rows cite these ids in their `Criteria` column, and `criterion_prds` in `.orchestration/plan-json.json` points them at this file.

| Id | Requirement | Priority |
| --- | --- | --- |
| REQ-001 | What the user can do or what must be true | must |
| REQ-002 | What the user can do or what must be true | should |

## 5. Risks and open questions

List what could go wrong and what you still need to find out, each with an owner.
