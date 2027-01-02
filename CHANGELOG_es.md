# Registro de cambios

Los cambios notables de ODD2RNG. Las versiones, con sus archivos zip, están
en [GitHub](https://github.com/nivaca/ODD2RNG/releases).

## 1.6.1 — 2027-01-01

- La documentación, revisada en español y en inglés: redacción más sucinta, y
  comillas “ ” en español. El programa funciona como en la 1.6.

## 1.6 — 2026-12-29

- Basta Python 3.14 o posterior (antes, 3.15), para `odd2rng.py`, su
  instalador y el script de publicación.
- El depósito de Zenodo lleva el código de la etiqueta en un `.zip`
  (`ODD2RNG-VERSIÓN-source.zip`, hecho con `git archive`), con su firma, un
  `SHA256SUMS` firmado y la clave pública; antes era un `.tar.gz`. `dist/`
  ya no guarda una copia: el ZIP de la versión, que se guarda allí, tiene
  los mismos archivos. `tools/zenodo.py` sigue aceptando un depósito con
  `.tar.gz`, como los borradores de antes.

## 1.5 — 2026-12-15

- Si el esquema nuevo solo difiere del anterior en la fecha de
  generación, el archivo anterior se queda como estaba, con la hora de
  ahora: git no ve ningún cambio, y el esquema sigue siendo más reciente
  que el ODD. El programa dice “Kept …” en lugar de “Wrote …”.
- La documentación del módulo está en español, y el código tiene más
  comentarios.
- El esquema se escribe con los permisos del archivo que reemplaza, o con
  los de un archivo nuevo (0o666 menos la umask). Antes quedaba siempre en
  0o600 y nadie más podía leerlo, porque el archivo temporal donde se
  escribe primero conserva el modo que le da mkstemp.
- Un archivo sin `<schemaSpec>` (un documento TEI, no un ODD) se rechaza
  con un error y código de salida 1; antes daba un `.rng` de 39 bytes, con
  solo la declaración XML, y código 0. Un resultado sin `<grammar>` ya no
  reemplaza el esquema.
- Un esquema anterior que no esté en UTF-8 ya no detiene el programa antes
  de la conversión: cuenta como cambiado.
- El guion de publicación (`tools/release.py`) pone la etiqueta con la
  dirección de la clave de firma como la de quien etiqueta, para que GitHub
  la muestre como verificada.

## 1.4 — 2026-12-01

- Las versiones se publican solo en GitHub; el repositorio de Codeberg ya no
  se mantiene al día, y `tools/release.py` no tiene pasos para Codeberg.

- Las versiones van firmadas: `tools/release.py` firma el zip,
  `SHA256SUMS` y la etiqueta con la clave del proyecto, comprueba cada firma
  con solo la clave publicada (`packaging/RPM-GPG-KEY-ODD2RNG`) y lo adjunta
  todo.

- Los textos en español dicen “línea de comandos”.

- `tools/zenodo.py`: la descripción del depósito es ahora el README entero
  de la etiqueta, en HTML. El borrador recibe además el colaborador (el
  director del proyecto), los idiomas, el copyright, el repositorio en
  GitHub, el lenguaje de programación y el estado del desarrollo; estos
  últimos, por la API de registros de Zenodo, porque la de depósitos no los
  admite. El token puede guardarse en el llavero del escritorio
  (`secret-tool store --label="Zenodo token" service zenodo`) en vez de en
  `$ZENODO_TOKEN`; `tools/zenodo.py check-token` dice si hay uno.

- `tools/zenodo.py` prepara el depósito de una versión en Zenodo. `collect`
  deja en `build/zenodo/` el árbol de la etiqueta como
  `ODD2RNG-VERSIÓN-source.tar.gz`, con su firma, un `SHA256SUMS` del
  depósito, firmado, y la clave pública, y comprueba cada firma con solo esa
  clave (`--packages` añade los archivos de la versión). `upload` lo sube a
  Zenodo como borrador, versión nueva del depósito si ya lo hay, y nunca lo
  publica. `tools/release.py` reúne ahora el depósito después de la etiqueta
  y lo sube como borrador, salvo con `--no-zenodo`. Los metadatos están en
  `.zenodo.json`.
- `tools/zenodo.py`: la descripción del depósito deja fuera la línea que
  lleva a los README en otras lenguas y la sección Screenshots, cuyas
  imágenes Zenodo no muestra.
- `tools/release.py` publica ahora cada versión en Zenodo
  (`tools/zenodo.py upload --publish`), en vez de dejar un borrador;
  `--zenodo-draft` todavía lo deja. `tools/zenodo.py publish` publica un
  borrador que ya está allí (por omisión, el que espera con el título del
  proyecto).
- `tools/test.py` corre las pruebas a la vez, cada archivo de `tests/` en
  un proceso propio, tantos a la vez como procesadores haya (`-j N`), los
  más lentos primero; así las corre `tools/release.py`.
- `tools/release.py` hace el zip, su firma y `SHA256SUMS` en
  `build/release/` (también allí lo deja `tools/bundle-zip.py`), y
  `tools/zenodo.py` el depósito en `build/zenodo/`; se publican desde allí y
  se borran al final. En `dist/` solo quedan el zip y el código fuente del
  depósito (`.tar.gz`), el más nuevo de cada uno, en lugar de los
  anteriores; las firmas y `SHA256SUMS`, no.

## 1.3 — 2026-11-21

- `docs/THIRD-PARTY_es.md` (y `docs/THIRD-PARTY.md`, en inglés): el software
  libre que usa ODD2RNG, y la licencia de cada uno, desde aquello con lo que
  corre (Python, saxonche, las TEI Stylesheets y la fuente de TEI) hasta
  aquello con que se prueba y se publica.
- La conversión no cambia.

## 1.2 — 2026-11-19

- py-xmlvalidate, el validador de Schematron que lee la configuración de
  ODD2RNG, pasa a llamarse py-schematron; los enlaces y `tools/release.py`
  cambian con él.
- La conversión no cambia.

## 1.1 — 2026-11-19

- `odd2rng.py --about` dice qué es el programa, quién lo hizo, su licencia
  y sus repositorios, y con qué se ejecuta en este equipo: Python,
  saxonche y Saxon, el archivo de configuración, y las TEI Stylesheets y la
  fuente de TEI que usaría (o por qué no las encontró).
- Pruebas (`tests/`, 15): la configuración y el orden de las ubicaciones,
  los mensajes y conversiones reales de un ODD pequeño. Se ejecutan en
  GitHub con cada push y cada lunes, con un clon de las TEI Stylesheets.
- `tools/release.py` publica una versión con una sola orden.
- La conversión no cambia.

## 1.0 — 2026-11-17

- Primera versión: el esquema RELAX NG a partir de un ODD de TEI, tal como
  lo hace la transformación "TEI ODD to RELAX NG XML" de oXygen, con un
  archivo de configuración para las TEI Stylesheets, la fuente de TEI y el
  idioma, y un instalador.
