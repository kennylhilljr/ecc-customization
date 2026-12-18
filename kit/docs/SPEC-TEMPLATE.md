# {{NAME}} specification

Section 0 is the part every work unit reads first. Keep it short and put the names, interfaces and formats the code must follow below it.

## 0. Scope and conventions

State what {{NAME}} does, what it does not do, and the vocabulary used below. Name the modules, settings keys and file formats here once; the rest of the document refers to them.

Each requirement has an id of the form `REQ-NNN` (or `REQ-AREA-NNN`), written once, as a heading. Write the requirement in one of the EARS forms:

- Ubiquitous: `The <system> shall <response>.`
- Event driven: `When <trigger>, the <system> shall <response>.`
- State driven: `While <state>, the <system> shall <response>.`
- Optional feature: `Where <feature is present>, the <system> shall <response>.`
- Unwanted behavior: `If <condition>, the <system> shall <response>.`

A requirement states one behavior that a test can pass or fail. The test plan maps every requirement to one or more acceptance tests (`AT-...` ids), and a plan row cites the requirement in its `Criteria` column.

## 1. Requirements

### REQ-001 Short title of the first requirement
Status: planned
Verify: AT-001
When <trigger>, the system shall <observable response>.

### REQ-002 Short title of the second requirement
Status: planned
Verify: AT-002
If <bad condition>, the system shall <safe response>.

## 2. Interfaces and formats

List each public interface, file format and setting with its exact name, type and default. Code follows this section; if it is wrong, record the conflict in a handoff instead of guessing.

## 3. Work breakdown

Name the units of work in the order they build. The milestone plan turns this into its task table.
