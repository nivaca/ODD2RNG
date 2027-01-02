How ODD2RNG was made
====================

ODD2RNG is a command, `odd2rng.py`, that turns a TEI ODD into its RELAX NG
schema the way oXygen does, without opening oXygen.  Nicolas Vaughan made
it in November 2026 for the schemas of the SMTrad project, whose editions
are checked against the RELAX NG generated from an ODD.

ODD2RNG is free software, under the GNU General Public License, version 3 or
later.  What it runs with keeps its own licence: Python under the PSF
License, saxonche (SaxonC-HE) under the Mozilla Public License 2.0, the TEI
Stylesheets under BSD-2-Clause or CC-BY-SA-3.0, and the TEI source under
BSD-2-Clause or CC-BY-3.0.  None of them is copied into the program.  The
full list, with what is used to test it, is in `docs/THIRD-PARTY.md`.

Nicolas Vaughan is Associate Professor of Literature at the School of Arts
and Humanities of the Universidad de los Andes, Bogotá, Colombia.

Here I explain how it was made, in seven stages.


1. What oXygen does
-------------------

Until then, every change to the smed schema meant opening the ODD in
oXygen and running its "TEI ODD to RELAX NG XML" transformation.  That
transformation is not a single stylesheet but an Ant build that ships with
oXygen's TEI framework, `stylesheet/rng/build-to.xml`, and I read it, with
the scenario that calls it, to see what it does.  It has two steps.  The
first, `odds/odd2odd.xsl`, expands the ODD against the TEI source,
`p5subset.xml`, with four parameters (`lang`, `defaultSource`, `verbose`
and `currentDirectory`), and writes the result next to the ODD, as
`NAME.processedodd`.  The second, `profiles/default/rng/to.xsl`, which
imports `odds/odd2relax.xsl`, turns that expanded ODD into RELAX NG, with
some ten more parameters; the build then deletes the `.processedodd`
file.  This explained a file I had seen appear for a moment next to the
ODD, while oXygen was open.

Before writing any program, I ran the two steps by hand with Saxon, with
the same parameters, and compared the result with the schema oXygen had
just made.  It was identical except for one line, the date in the header
comment ("Schema generated from ODD source ...").


2. The script
-------------

`odd2rng.py` does those two steps with saxonche, Saxon for Python.  By
default it writes `out/NAME.rng` next to the ODD, where oXygen writes it,
and `-o` gives another place.  Two things are done differently.  The
expanded ODD goes to a temporary folder, not next to the ODD, so nothing
appears in the schema's repository even for a moment.  And the schema is
written to a temporary file that then replaces the old one, so an editor
or a validator that reads it at that moment never sees half a schema.

The last line of the output says whether the schema changed apart from
that date: "It is new", "The schema changed", or "Unchanged apart from
the generation date", in which case there is nothing worth committing.
Before generating, the script reads the old schema without its date line;
afterwards it compares.


3. Where the stylesheets are
----------------------------

The first version took the TEI Stylesheets and `p5subset.xml` from
oXygen's own folder.  But I keep a clone of the TEI Stylesheets in
`~/dev/TEI/Stylesheets`, newer than oXygen's (7.62.0a against 7.60.0),
and it also brings the TEI source, in `source/p5subset.xml`.  So the
script was made to take the stylesheets from that clone and, by default,
the TEI source from the same folder.

When the script got a repository of its own, a fixed path to my folders
no longer made sense.  The location now comes, in this order, from the
command line (`--stylesheets`, `--p5subset`), from the environment
variables `TEI_STYLESHEETS` and `TEI_P5SUBSET`, or from a configuration
file, `config.toml`, in the user's settings folder
(`~/.config/odd2rng/` on Linux), as in my other programs.  The TEI source
can be left out: the script looks for `source/p5subset.xml` in a clone and
for `odd/p5subset.xml` beside oXygen's stylesheet folder.  If nothing says
where the stylesheets are, the error names the configuration file and
shows the line to write in it, and `--show-config` tells which file and
which folders are in use.


4. Installation and distribution
--------------------------------

`odd2rng-install.py` puts a symbolic link to the script in `~/bin`, as
`py-schematron-install.py` does for py-schematron, so the command works
from any folder and a `git pull` in the clone updates it.  It never
overwrites a file, nor a link that points elsewhere unless asked, and it
says whether `~/bin` is on the PATH and whether `python3` has saxonche.
It also writes the configuration file, if there is none, with the
stylesheet folder given to it.  `tools/bundle-zip.py` makes the zip of
each release from the files that git tracks.


5. Signed releases, Zenodo, GitHub only
---------------------------------------

Version 1.4 changed how the program is released, not what it does: the
conversion is the same.  `tools/release.py`, a copy of py-schematron's
script, now signs the zip, a `SHA256SUMS` of it and the tag with the
project's key, and checks every signature with only the published key
before anything goes out.  Each release is also deposited on Zenodo,
with the tree of the tag and its signatures (`tools/zenodo.py`); the zip
and the deposit are made in `build/` and deleted once published, and
only the newest zip and source archive stay in `dist/`.  The tests now
run at once, each file in a process of its own (`tools/test.py`).  And
the releases are published on GitHub only: the repository on Codeberg
stays, but it is no longer kept up to date, and the release script lost
its Codeberg steps.


6. Safer output
---------------

Version 1.5 came from using the program every day from Emacs, through
py-schematron.el, which now makes the schema again when the ODD is newer.
Three things went wrong there.  The schema was always readable only by
me: it is first written to a temporary file, which `mkstemp` makes with
mode 600, and `os.replace` keeps that mode.  Now the new file takes the
permissions of the one it replaces, or those the umask gives a new
file.  Then, a TEI document given by mistake for the ODD produced a
"schema" of 39 bytes, only the XML declaration, and the script said "It
is new" and ended without error.  Now a file without `<schemaSpec>` is
refused before the stylesheets run, and a result without a RELAX NG
`<grammar>` never replaces the schema.  And every conversion rewrote the
schema even when nothing but its date had changed, so git showed a
change after each one.  Now the old file stays as it was, and only its
time is brought up to now, so that whoever compares the dates of the ODD
and the schema still finds the schema up to date.  A previous schema not
in UTF-8 no longer stops the script, and the program's docstring and
comments are now mostly in Spanish.

The same evening a new clone of the TEI Stylesheets, from their
development branch, made a broken schema of the SMTrad ODD: the
attribute `type` twice in att.entryLike.  The cause was not the script,
which with the released Stylesheets 7.61.0 makes the same schema as
oXygen, but the Stylesheets' new way of reading `attRef`, which fails
with any P5 source older than 4.11.0; I reported it to the TEI
(TEIC/Stylesheets#831).  Since then I keep the clone on a released tag.

7. Python 3.14 is enough
------------------------

The script asked for Python 3.15 from its first version, but nothing in
it needs so new a Python.  Since 1.6 it asks for 3.14, the minimum of my
other projects, and the same holds for its installer and for
`tools/release.py`.  The whole test suite passes with both versions.

Testing
-------

The schema the script makes was compared with oXygen's on the smed ODD,
with oXygen's TEI Stylesheets and with the newer clone: in both cases the
only difference is the date in the header.  The schema it makes also
gives the same results when the SMTrad Latin edition (about 26,000
lines) is checked with py-schematron, and the edition stays valid
against it with jing.  The installer and the configuration were tried in
throwaway folders (with `ODD2RNG_CONFIG` and `--bin`): a first install,
a second one, a file and a foreign link already in place, `--force`,
`--uninstall`, a relative path in the configuration, a file that is not
TOML, an unknown setting, a folder that is not the TEI Stylesheets, and
the order of the command line, the environment and the file.  A
conversion takes about five seconds.  The program has three files, about
560 lines.

Version 1.1 turned those checks into a test suite of 15 tests, which run on
GitHub at every push and every Monday with a new clone of the TEI
Stylesheets, so that a change upstream shows up within a week.  The suite
converts a small ODD for real, which takes about a second, and checks the
schema against a valid and an invalid document with lxml.  The same version
added `--about`, which says which Python, saxonche, configuration file,
Stylesheets and TEI source the program would use.  With those of the output,
the release tools and the deposit on Zenodo, there are now 49 tests, in
three files.
