# Changelog

All notable changes to ODD2RNG. The releases, with their zip files, are on
[GitHub](https://github.com/nivaca/ODD2RNG/releases).

## 1.6.1 — 2027-01-01

- The documentation was revised, in English and in Spanish: plainer wording,
  and curly quotes in the Spanish. The program works as in 1.6.

## 1.6 — 2026-12-29

- Python 3.14 or later is enough (it was 3.15), for `odd2rng.py`, its
  installer and the release script.
- The Zenodo deposit holds the source of the tag as a `.zip`
  (`ODD2RNG-VERSION-source.zip`, made by `git archive`), with its signature,
  a signed `SHA256SUMS` and the public key; before, it was a `.tar.gz`.
  `dist/` no longer keeps a copy of it: the ZIP of the release, kept there,
  has the same files. `tools/zenodo.py` still takes a deposit with a
  `.tar.gz`, as older drafts have.

## 1.5 — 2026-12-15

- When the new schema differs from the old one only in its generation
  date, the old file is kept as it was, with the time of now: git sees no
  change, and the schema is still newer than the ODD. The script says
  "Kept …" instead of "Wrote …".
- The module's docstring is in Spanish, and the code has more comments.
- The schema is written with the permissions of the file it replaces, or
  those of a new file (0o666 less the umask); it was always 0o600, so
  that no one else could read it, because the temporary file it is first
  written to keeps mkstemp's mode.
- A file without a `<schemaSpec>` (a TEI document, not an ODD) is refused
  with an error and exit code 1; it used to give a 39-byte `.rng` with
  only the XML declaration, and exit code 0. A result without a
  `<grammar>` no longer replaces the schema either.
- A previous schema that is not UTF-8 no longer stops the script before
  the conversion; it counts as changed.
- The release script (`tools/release.py`) makes the tag with the address of
  the signing key as the tagger's, so that GitHub shows the tag as verified.

## 1.4 — 2026-12-01

- Releases are published on GitHub only; the Codeberg repository is no
  longer kept up to date, and `tools/release.py` has no Codeberg steps.

- Releases are signed: `tools/release.py` signs the zip, `SHA256SUMS` and
  the tag with the project's key, checks every signature with only the
  published key (`packaging/RPM-GPG-KEY-ODD2RNG`), and attaches it all.

- Spanish texts say “línea de comandos” for the command line.

- `tools/zenodo.py`: the description of the deposit is now the whole README
  of the tag, in HTML. The draft also gets the contributor (the project
  leader), the languages, the copyright, the repository on GitHub, the
  programming language and the development status, these last through
  Zenodo's records API (its deposit API does not take them). The token can
  be kept in the desktop keyring
  (`secret-tool store --label="Zenodo token" service zenodo`) instead of
  `$ZENODO_TOKEN`; `tools/zenodo.py check-token` says whether there is one.

- `tools/zenodo.py` prepares the deposit of a release for Zenodo. `collect`
  puts in `build/zenodo/` the tree of the tag as
  `ODD2RNG-VERSION-source.tar.gz`, with its signature, a signed `SHA256SUMS`
  of the deposit and the public key, and checks every signature with only
  that key (`--packages` adds the files of the release). `upload` sends it
  to Zenodo as a draft, a new version of the deposit if there is one
  already, and never publishes it. `tools/release.py` now collects the
  deposit after the tag and uploads it as a draft, unless `--no-zenodo`. The
  metadata are in `.zenodo.json`.
- `tools/zenodo.py`: the description of the deposit leaves out the line
  that points to the README in other languages and the Screenshots section,
  whose images Zenodo does not show.
- `tools/release.py` now publishes each release on Zenodo
  (`tools/zenodo.py upload --publish`), instead of leaving a draft;
  `--zenodo-draft` still leaves one. `tools/zenodo.py publish` publishes a
  draft already there (by default the one waiting with the project's title).
- `tools/test.py` runs the tests at once, each file of `tests/` in a
  process of its own, as many at a time as there are processors (`-j N`),
  the slowest first; `tools/release.py` runs them so.
- `tools/release.py` makes the zip, its signature and `SHA256SUMS` in
  `build/release/` (`tools/bundle-zip.py` puts it there too), and
  `tools/zenodo.py` the deposit in `build/zenodo/`; both are published from
  there and deleted at the end of the release. Only the zip and the source
  archive of the deposit (`.tar.gz`) are kept in `dist/`, the newest of
  each, in place of older ones; the signatures and `SHA256SUMS` are not.

## 1.3 — 2026-11-21

- `docs/THIRD-PARTY.md` (and `docs/THIRD-PARTY_es.md`, in Spanish): the
  open-source software ODD2RNG uses, and the licence of each, from what it
  runs with (Python, saxonche, the TEI Stylesheets and the TEI source) to
  what it is tested and released with.
- The conversion does not change.

## 1.2 — 2026-11-19

- py-xmlvalidate, the Schematron validator that reads ODD2RNG's
  configuration, is renamed py-schematron: the links and
  `tools/release.py` follow.
- The conversion does not change.

## 1.1 — 2026-11-19

- `odd2rng.py --about` says what the program is, who made it, its licence
  and repositories, and what it runs with here: Python, saxonche and Saxon,
  the configuration file, and the TEI Stylesheets and TEI source it would
  use (or why they were not found).
- Tests (`tests/`, 15): the configuration and the order of the locations,
  the messages, and real conversions of a small ODD. They run on GitHub at
  every push and every Monday, with a clone of the TEI Stylesheets.
- `tools/release.py` makes a release in one command.
- The conversion does not change.

## 1.0 — 2026-11-17

- First version: the RELAX NG schema from a TEI ODD, as oXygen's "TEI ODD
  to RELAX NG XML" transformation makes it, with a configuration file for
  the TEI Stylesheets, the TEI source and the language, and an installer.
