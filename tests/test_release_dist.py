# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of ODD2RNG. See the LICENSE file for details.
"""Pruebas de lo que tools/release.py guarda en dist/ al final de una versión.

Se guardan el zip (también el del código de la extensión) y el .vsix de la
extensión, cada uno en lugar de sus versiones anteriores; nada más (ni las
firmas, ni SHA256SUMS, ni el código fuente del depósito, cuyo .tar.gz de
antes se borra), y lo que no es de otra versión del mismo archivo no se toca.  Todo ocurre en
una carpeta temporal: nunca en el dist/ del proyecto.
"""

import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("release", ROOT / "tools" / "release.py")
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class KeepInDistTest(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="release-dist-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.out, self.dist = self.tmp / "out", self.tmp / "dist"
        self.out.mkdir()
        patch = mock.patch.object(release, "say", lambda text="": None)
        patch.start()
        self.addCleanup(patch.stop)

    def made(self, name: str, text: str = "new") -> Path:
        path = self.out / name
        path.write_text(text)
        return path

    def test_newest_zip_replaces_older_ones(self):
        self.dist.mkdir()
        for name in ("py-schematron-v.2.0.zip", ".gitignore", "notes.txt",
                     "py-schematron.el-v.0.3.0.zip"):
            (self.dist / name).write_text("old")
        files = [self.made("py-schematron-v.2.1.zip"), self.made("py-schematron-v.2.1.zip.asc"),
                 self.made("SHA256SUMS")]
        kept = release.keep_in_dist(files, self.dist, repo="py-schematron")
        self.assertEqual([p.name for p in kept], ["py-schematron-v.2.1.zip"])
        self.assertEqual(sorted(p.name for p in self.dist.iterdir()),
                         [".gitignore", "notes.txt", "py-schematron-v.2.1.zip",
                          "py-schematron.el-v.0.3.0.zip"])
        self.assertEqual((self.dist / "py-schematron-v.2.1.zip").read_text(), "new")

    def test_an_old_source_tarball_is_deleted(self):
        # dist/ ya no guarda el código fuente del depósito: el zip tiene lo mismo
        self.dist.mkdir()
        for name in ("py-schematron-1.9-source.tar.gz", "py-schematron-2.0-source.tar.gz",
                     "py-schematron.el-0.3.0-source.tar.gz", "py-schematron-vscode-0.6.0-source.tar.gz"):
            (self.dist / name).write_text("old")
        kept = release.keep_in_dist([self.made("py-schematron-v.2.1.zip")], self.dist,
                                    repo="py-schematron")
        self.assertEqual([p.name for p in kept], ["py-schematron-v.2.1.zip"])
        # (the other projects' tarballs are not this one's)
        self.assertEqual(sorted(p.name for p in self.dist.iterdir()),
                         ["py-schematron-v.2.1.zip", "py-schematron-vscode-0.6.0-source.tar.gz",
                          "py-schematron.el-0.3.0-source.tar.gz"])

    def test_without_repo_old_tarballs_stay(self):
        self.dist.mkdir()
        (self.dist / "ODD2RNG-0.9-source.tar.gz").write_text("old")
        release.keep_in_dist([self.made("ODD2RNG-v.1.0.zip")], self.dist)
        self.assertTrue((self.dist / "ODD2RNG-0.9-source.tar.gz").is_file())

    def test_the_source_tarball_is_not_kept(self):
        # un .tar.gz que llegue entre los archivos no se copia
        kept = release.keep_in_dist([self.made("ODD2RNG-v.1.0.zip"),
                                     self.made("ODD2RNG-1.0-source.tar.gz")], self.dist)
        self.assertEqual([p.name for p in kept], ["ODD2RNG-v.1.0.zip"])
        self.assertEqual(sorted(p.name for p in self.dist.iterdir()), ["ODD2RNG-v.1.0.zip"])

    def test_the_vsix_is_kept_too(self):
        self.dist.mkdir()
        (self.dist / "py-schematron-vscode-v.0.6.0.zip").write_text("old")
        (self.dist / "validate-schematron-0.6.0.vsix").write_text("old")
        (self.dist / "py-schematron-vscode-0.6.0-source.tar.gz").write_text("old")
        kept = release.keep_in_dist([self.made("validate-schematron-0.6.1.vsix"),
                                     self.made("validate-schematron-0.6.1.vsix.asc"),
                                     self.made("py-schematron-vscode-v.0.6.1.zip")], self.dist,
                                    repo="py-schematron-vscode")
        self.assertEqual([p.name for p in kept], ["validate-schematron-0.6.1.vsix",
                                                  "py-schematron-vscode-v.0.6.1.zip"])
        self.assertEqual(sorted(p.name for p in self.dist.iterdir()),
                         ["py-schematron-vscode-v.0.6.1.zip", "validate-schematron-0.6.1.vsix"])

    def test_the_extension_publishes_a_zip_of_its_source(self):
        # La extensión publica el .vsix y, aparte, el zip de su código
        self.assertEqual([p.name for p in release.VSCode().assets("0.6.1")],
                         ["validate-schematron-0.6.1.vsix", "py-schematron-vscode-v.0.6.1.zip"])
        for k in (release.Program(), release.Emacs(), release.Odd2rng()):
            self.assertEqual(k.assets("1.0"), [k.asset("1.0")])

    def test_the_same_version_again_is_replaced(self):
        self.dist.mkdir()
        (self.dist / "ODD2RNG-v.1.0.zip").write_text("old")
        release.keep_in_dist([self.made("ODD2RNG-v.1.0.zip")], self.dist)
        self.assertEqual((self.dist / "ODD2RNG-v.1.0.zip").read_text(), "new")

    def test_a_missing_file_stops_the_release(self):
        with self.assertRaises(release.Failure):
            release.keep_in_dist([self.out / "py-schematron-v.2.1.zip"], self.dist)

    def test_older_versions(self):
        for name, pattern in (("py-schematron-v.2.1.zip", "py-schematron-v.*.zip"),
                              ("py-schematron.el-v.0.3.0.zip", "py-schematron.el-v.*.zip"),
                              ("ODD2RNG-v.1.0.zip", "ODD2RNG-v.*.zip"),
                              ("py-schematron-vscode-v.0.6.1.zip", "py-schematron-vscode-v.*.zip"),
                              ("py-schematron-vscode-v.0.6.1rc1.zip", "py-schematron-vscode-v.*.zip")):
            self.assertEqual(release.older_versions(name), pattern)


if __name__ == "__main__":
    unittest.main()
