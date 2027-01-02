#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of ODD2RNG. See the LICENSE file for details.
"""Genera el esquema RELAX NG de un ODD de TEI, como la transformación “TEI ODD to
RELAX NG XML” de oXygen.

    odd2rng.py ODD [-o RNG] [--stylesheets CARPETA] [--p5subset ARCHIVO] [--lang IDIOMA]
    odd2rng.py --show-config
    odd2rng.py --about

Por ejemplo, odd2rng.py smed-schema.xml escribe out/smed-schema.rng junto al
ODD, donde lo escribe oXygen.

Los dos pasos son los de oXygen (stylesheet/rng/build-to.xml en su marco de
TEI), con los mismos parámetros:

1. odds/odd2odd.xsl expande el ODD con la fuente de TEI, p5subset.xml;
2. profiles/default/rng/to.xsl (que importa odds/odd2relax.xsl) convierte el
   ODD expandido en RELAX NG.

Con las mismas TEI Stylesheets y la misma fuente que oXygen, el resultado es
idéntico al suyo, salvo por la fecha de su comentario inicial (“Schema
generated from ODD source ...”).

Dónde están las TEI Stylesheets, en este orden: --stylesheets, la variable de
entorno TEI_STYLESHEETS o `stylesheets` en el archivo de configuración.  La
fuente de TEI, igual: --p5subset, TEI_P5SUBSET, `p5subset` en el archivo de
configuración, o si no source/p5subset.xml en una copia de las Stylesheets (u
odd/p5subset.xml junto a la carpeta stylesheet de oXygen).  El archivo de
configuración es config.toml en la carpeta de ajustes ($ODD2RNG_CONFIG nombra
otra):

    Linux     $XDG_CONFIG_HOME/odd2rng/config.toml (casi siempre ~/.config)
    macOS     ~/Library/Application Support/odd2rng/config.toml
    Windows   %APPDATA%\\odd2rng\\config.toml

por ejemplo:

    stylesheets = "~/dev/TEI/Stylesheets"
    # p5subset = "~/dev/TEI/Stylesheets/source/p5subset.xml"
    # lang = "en"

A diferencia de oXygen, el ODD expandido va a una carpeta temporal, no junto
al ODD, y el esquema se escribe de forma atómica (en un archivo temporal que
luego lo reemplaza), así que ningún editor ni validador lo lee a medio
escribir; el archivo nuevo conserva los permisos del que reemplaza.  Si el
esquema no cambió más que en esa fecha, el anterior se queda como estaba y
solo se le pone la hora de ahora: git no ve ningún cambio, y quien compare
fechas lo sabe al día.  Un archivo sin <schemaSpec> no es un ODD y se rechaza.

Necesita Python 3.14 o posterior, con saxonche (pip install saxonche).
"""

import sys

if sys.version_info < (3, 14):
    sys.exit(f"odd2rng.py needs Python 3.14 or later; this is "
             f"Python {sys.version.split()[0]}.")

import argparse  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
import tomllib  # noqa: E402
import xml.etree.ElementTree as ET  # noqa: E402
from pathlib import Path  # noqa: E402

__version__ = "1.6.1"

# la línea con la fecha de generación, que cambia en cada conversión
STAMP = re.compile(r"Schema generated from ODD source [^\n]*")
RNG_NS = "http://relaxng.org/ns/structure/1.0"
# the only settings config.toml may have
CONFIG_KEYS = {"stylesheets", "p5subset", "lang"}


def config_dir() -> Path:
    """The settings folder: $ODD2RNG_CONFIG, else the system's usual one."""
    if os.environ.get("ODD2RNG_CONFIG"):
        return Path(os.environ["ODD2RNG_CONFIG"]).expanduser()
    # la carpeta habitual de cada sistema
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "odd2rng"


def config_path() -> Path:
    return config_dir() / "config.toml"


def load_config() -> dict:
    """The configuration file's settings ({} if there is no file)."""
    path = config_path()
    try:
        with open(path, "rb") as f:
            data = tomllib.load(f)
    except FileNotFoundError:
        return {}
    except tomllib.TOMLDecodeError as e:
        sys.exit(f"{path} is not valid TOML: {e}")
    # una errata en un nombre no debe pasar en silencio
    unknown = set(data) - CONFIG_KEYS
    if unknown:
        sys.exit(f"{path}: unknown setting(s) {', '.join(sorted(unknown))}; "
                 f"the settings are {', '.join(sorted(CONFIG_KEYS))}.")
    for key, value in data.items():
        if not isinstance(value, str):
            sys.exit(f"{path}: {key} must be a string, in quotes.")
    return data


def sources(arg, env_var, config, key):
    """Where a location may come from, in order: (value, origin, path)."""
    for value, origin in ((arg, f"--{key}"), (os.environ.get(env_var), env_var),
                          (config.get(key), str(config_path()))):
        if value:
            p = Path(value).expanduser()
            if origin == str(config_path()) and not p.is_absolute():
                p = config_dir() / p           # relative to the configuration file
            yield p, origin


def find_stylesheets(arg, config) -> Path:
    # la primera fuente que dé un valor manda, aunque sea errónea
    for d, origin in sources(arg, "TEI_STYLESHEETS", config, "stylesheets"):
        if not (d / "odds/odd2odd.xsl").is_file():
            sys.exit(f"{d} (from {origin}) is not a TEI Stylesheets folder: "
                     f"it has no odds/odd2odd.xsl.")
        return d.resolve()
    sys.exit(f"Where are the TEI Stylesheets?  Give their folder with --stylesheets, "
             f"or set it once in {config_path()}:\n\n"
             f'    stylesheets = "~/dev/TEI/Stylesheets"\n\n'
             f"(a clone of https://github.com/TEIC/Stylesheets, or oXygen's "
             f"frameworks/tei/xml/tei/stylesheet).")


def find_p5subset(arg, config, stylesheets: Path) -> Path:
    for f, origin in sources(arg, "TEI_P5SUBSET", config, "p5subset"):
        if not f.is_file():
            sys.exit(f"{f} (from {origin}) does not exist.")
        return f.resolve()
    # sin valor dado, se busca donde suele estar
    candidates = [stylesheets / "source/p5subset.xml",        # a Stylesheets checkout
                  stylesheets.parent / "odd/p5subset.xml"]    # oXygen's layout
    for f in candidates:
        if f.is_file():
            return f.resolve()
    sys.exit(f"Cannot find p5subset.xml, the TEI source (looked for "
             f"{' and '.join(str(c) for c in candidates)}).  Give it with --p5subset, "
             f"or set p5subset in {config_path()}; it can be downloaded from "
             f"https://www.tei-c.org/release/xml/tei/odd/p5subset.xml")


def without_stamp(path: Path) -> str | None:
    """The schema's text without its generation date, or None if absent."""
    try:
        # un archivo previo que no sea UTF-8 solo cuenta como distinto
        return STAMP.sub("", path.read_text(encoding="utf-8", errors="replace"))
    except FileNotFoundError:
        return None


def has_schema_spec(odd: Path) -> bool | None:
    """Whether the ODD has a schemaSpec: True, False, or None when it
    cannot be read here (not well-formed, or with entities), and then
    odd2odd.xsl is left to judge it."""
    try:
        for _, el in ET.iterparse(odd, events=("start",)):
            # con espacio de nombres o sin él
            if el.tag.rpartition("}")[2] == "schemaSpec":
                return True
        return False
    except ET.ParseError:
        return None


def is_grammar(path: Path) -> bool:
    """Whether the file is a RELAX NG schema: its root is rng:grammar."""
    try:
        for _, el in ET.iterparse(path, events=("start",)):
            return el.tag == f"{{{RNG_NS}}}grammar"
    except ET.ParseError:
        pass
    return False


def new_file_mode(out: Path) -> int:
    """The permissions for the schema: those of the file it replaces, or
    the usual ones for a new file (0o666 less the umask).  A temporary
    file from mkstemp is 0o600, and os.replace would keep that."""
    try:
        return out.stat().st_mode & 0o7777
    except FileNotFoundError:
        umask = os.umask(0)          # (la única forma de leerla es cambiarla)
        os.umask(umask)
        return 0o666 & ~umask


def generate(odd: Path, out: Path, stylesheets: Path, p5subset: Path, lang: str) -> bool:
    """Make OUT from ODD; return False when OUT was kept, because the new
    schema differs from it only in the generation date."""
    from saxonche import PySaxonApiError, PySaxonProcessor

    def transform(proc, xslt, stylesheet, params, source, target):
        # cada hoja se compila de nuevo: odd2odd y to.xsl no comparten nada
        try:
            exe = xslt.compile_stylesheet(stylesheet_file=str(stylesheet))
            for name, value in params.items():
                exe.set_parameter(name, proc.make_string_value(value))
            exe.transform_to_file(source_file=str(source), output_file=str(target))
        except PySaxonApiError as e:
            sys.exit(f"{stylesheet.name} failed: {e}")
        if not target.is_file() or target.stat().st_size == 0:
            sys.exit(f"{stylesheet.name} produced no output.")

    with PySaxonProcessor(license=False) as proc, \
            tempfile.TemporaryDirectory(prefix="odd2rng-") as tmp:
        # un ODD puede traer partes suyas con xi:include
        proc.set_configuration_property("http://saxon.sf.net/feature/xinclude-aware", "true")
        xslt = proc.new_xslt30_processor()
        expanded = Path(tmp) / (odd.name + ".processedodd")
        print(f"Expanding {odd.name} against {p5subset} ...", flush=True)
        transform(proc, xslt, stylesheets / "odds/odd2odd.xsl",
                  {"lang": lang, "defaultSource": str(p5subset), "verbose": "false",
                   "currentDirectory": str(odd.parent)},
                  odd, expanded)
        print(f"Generating RELAX NG with {stylesheets} ...", flush=True)
        out.parent.mkdir(parents=True, exist_ok=True)
        # the temporary file sits beside the schema, so that os.replace is atomic
        fd, partial = tempfile.mkstemp(prefix=out.name + ".", suffix=".tmp", dir=out.parent)
        os.close(fd)
        try:
            transform(proc, xslt, stylesheets / "profiles/default/rng/to.xsl",
                      {"inputDir": str(odd.parent) + "/", "lang": lang, "doclang": lang,
                       "documentationLanguage": lang, "verbose": "false",
                       "logoFile": "_slidelogo.png", "summaryDoc": "false",
                       "displayMode": "rnc", "directory": str(out.parent)},
                      expanded, Path(partial))
            # Sin <grammar> no hay esquema: el anterior se queda como está.
            if not is_grammar(Path(partial)):
                sys.exit(f"{odd.name} gave no RELAX NG schema (no <grammar> in the "
                         f"result); {out.name} was left as it was.")
            # Solo cambió la fecha: el archivo anterior se queda (git no ve
            # cambios) y se le pone la hora de ahora, como recién escrito.
            if without_stamp(Path(partial)) == without_stamp(out):
                os.utime(out)
                return False
            os.chmod(partial, new_file_mode(out))
            os.replace(partial, out)
            return True
        finally:
            if os.path.exists(partial):
                os.unlink(partial)


def show_config(args, config):
    path = config_path()
    print(f"Configuration file: {path}" + ("" if path.is_file() else " (does not exist)"))
    for key in sorted(config):
        print(f"  {key} = {config[key]!r}")
    stylesheets = find_stylesheets(args.stylesheets, config)
    print(f"TEI Stylesheets: {stylesheets}")
    print(f"TEI source:      {find_p5subset(args.p5subset, config, stylesheets)}")
    print(f"Language:        {args.lang or config.get('lang') or 'en'}")


def about(args) -> str:
    """The text of --about: what this is, whose, its licence and where it
    lives, and what it runs with here (Python, saxonche and Saxon, the
    configuration file, the TEI Stylesheets and source it would use)."""
    from importlib.metadata import PackageNotFoundError, version

    def located(find):
        try:
            return str(find())
        except SystemExit as e:                  # (not found: say why)
            why = str(e.code).splitlines()[0]
            if why.startswith("Where are"):      # (nothing given anywhere)
                why = "give them with --stylesheets, TEI_STYLESHEETS or the configuration file"
            return f"not found: {why}"
    try:
        saxonche = version("saxonche")
        from saxonche import PySaxonProcessor
        with PySaxonProcessor(license=False) as proc:
            saxonche += f" ({proc.version})"
    except (PackageNotFoundError, ImportError):
        saxonche = "not installed (pip install saxonche)"
    config = load_config()
    stylesheets = located(lambda: find_stylesheets(args.stylesheets, config))
    p5subset = (located(lambda: find_p5subset(args.p5subset, config, Path(stylesheets)))
                if not stylesheets.startswith("not found") else "(needs the Stylesheets)")
    path = config_path()
    return f"""odd2rng.py {__version__}
RELAX NG schemas from TEI ODDs, made as oXygen's "TEI ODD to RELAX NG XML"
transformation makes them, with the TEI Stylesheets and Saxon.

Author:          Nicolas Vaughan <nicolasvaughan@proton.me>
Licence:         GNU General Public License, version 3 or later
Code:            https://github.com/nivaca/ODD2RNG

This script:     {Path(__file__).resolve()}
Python:          {sys.version.split()[0]} ({sys.executable})
saxonche:        {saxonche}
Configuration:   {path}{"" if path.is_file() else " (does not exist)"}
TEI Stylesheets: {stylesheets}
TEI source:      {p5subset}"""


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="odd2rng.py",
        description="Generate the RELAX NG schema from a TEI ODD, as oXygen does.",
        epilog=f"Configuration file: {config_path()}")
    parser.add_argument("odd", nargs="?", type=Path, help="the ODD")
    parser.add_argument("-o", "--output", type=Path, metavar="RNG",
                        help="where to write the schema (default: out/NAME.rng next to the ODD)")
    parser.add_argument("--stylesheets", metavar="DIR",
                        help="the TEI Stylesheets folder (default: from TEI_STYLESHEETS "
                             "or the configuration file)")
    parser.add_argument("--p5subset", metavar="FILE",
                        help="the TEI source, p5subset.xml (default: from TEI_P5SUBSET, the "
                             "configuration file, or source/p5subset.xml in the Stylesheets)")
    parser.add_argument("--lang", help="documentation language (default: en)")
    parser.add_argument("--show-config", action="store_true",
                        help="show the configuration file and the locations in use, and exit")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--about", action="store_true",
                        help="what this program is, whose, its licence and where it lives, "
                             "and what it runs with here; then exit")
    args = parser.parse_args(argv)
    # --about funciona aun con un archivo de configuración roto
    if args.about:
        print(about(args))
        return
    config = load_config()

    if args.show_config:
        show_config(args, config)
        return
    if args.odd is None:
        parser.error("the ODD is required")
    odd = args.odd.expanduser().resolve()
    if not odd.is_file():
        sys.exit(f"No such ODD: {odd}")
    # a TEI document, not an ODD: say so before running the stylesheets
    if has_schema_spec(odd) is False:
        sys.exit(f"{odd} is not an ODD: it has no <schemaSpec>.")
    # where oXygen writes it, unless -o says otherwise
    out = (args.output.expanduser().resolve() if args.output
           else odd.parent / "out" / (odd.stem + ".rng"))
    stylesheets = find_stylesheets(args.stylesheets, config)
    p5subset = find_p5subset(args.p5subset, config, stylesheets)
    lang = args.lang or config.get("lang") or "en"

    new = not out.exists()
    start = time.perf_counter()
    written = generate(odd, out, stylesheets, p5subset, lang)
    size, seconds = out.stat().st_size // 1024, time.perf_counter() - start
    if not written:
        print(f"Kept {out} ({size} KB, {seconds:.1f} s).")
        print("Unchanged apart from the generation date: the file was left as it was, "
              "with the time of now.")
        return
    print(f"Wrote {out} ({size} KB, {seconds:.1f} s).")
    # (nuevo, o distinto en algo más que la fecha)
    print("It is new." if new else "The schema changed.")


if __name__ == "__main__":
    main()
