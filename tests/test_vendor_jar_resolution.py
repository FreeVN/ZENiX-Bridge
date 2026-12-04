"""De detectieseam: resolve_vendor_jar en validate_vendor_jar.

Getest zonder echte vendor-jar: de fixture in tests/fixtures is een synthetische
zip met enkel de klassenaam die de validatie eist (geen EuroICC-code).
"""
import os
import zipfile
from pathlib import Path

import pytest

import core

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "fake-vendor.jar"


def _jar(path, with_class=True):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        if with_class:
            z.writestr(core.VENDOR_JAR_CLASS, b"\xca\xfe\xba\xbe")
    return str(path)


def _modules(root):
    return Path(root) / "ringbustool" / "modules"


# ---------------------------------------------------------------- validatie --

def test_fixture_is_een_geldige_vendor_jar():
    assert core.validate_vendor_jar(str(FIXTURE)) == (True, core.JAR_OK)


def test_jar_zonder_configuratieklasse_is_ongeldig(tmp_path):
    path = _jar(tmp_path / "configuration-1.0.jar", with_class=False)
    assert core.validate_vendor_jar(path) == (False, core.JAR_INVALID)


def test_niet_zip_bestand_is_ongeldig(tmp_path):
    path = tmp_path / "configuration.jar"
    path.write_bytes(b"dit is geen zip")
    assert core.validate_vendor_jar(str(path)) == (False, core.JAR_INVALID)


def test_map_als_jar_is_onleesbaar(tmp_path):
    path = tmp_path / "configuration.jar"
    path.mkdir()
    assert core.validate_vendor_jar(str(path)) == (False, core.JAR_UNREADABLE)


def test_ontbrekend_bestand_is_missing(tmp_path):
    assert core.validate_vendor_jar(str(tmp_path / "bestaat-niet.jar")) == (
        False, core.JAR_MISSING)


# ------------------------------------------------------------------ resolutie --

def test_env_wint_van_alle_detectie(tmp_path):
    jar = _jar(tmp_path / "aangewezen.jar")
    install = _modules(tmp_path / "install")
    _jar(install / "ext" / "configuration.jar")

    r = core.resolve_vendor_jar(env={"ZENIX_VENDOR_JAR": jar,
                                     "RINGBUSTOOL_HOME": str(tmp_path / "install")})

    assert r.valid and r.path == jar and r.source == "env"


def test_ongeldige_env_valt_niet_terug(tmp_path):
    """ADR 0004: een expliciete, ongeldige keuze stopt de detectie."""
    bad = _jar(tmp_path / "geen-vendor.jar", with_class=False)
    install = _modules(tmp_path / "install")
    _jar(install / "ext" / "configuration.jar")

    r = core.resolve_vendor_jar(env={"ZENIX_VENDOR_JAR": bad,
                                     "RINGBUSTOOL_HOME": str(tmp_path / "install")})

    assert r.valid is False
    assert r.source == "env"
    assert r.reason == core.JAR_INVALID
    assert r.path == bad


def test_ongeldige_bewaarde_keuze_valt_niet_terug(tmp_path):
    bad = str(tmp_path / "verdwenen.jar")
    install = _modules(tmp_path / "install")
    _jar(install / "ext" / "configuration.jar")

    r = core.resolve_vendor_jar(config={"vendor_jar": bad},
                                env={"RINGBUSTOOL_HOME": str(tmp_path / "install")})

    assert r.valid is False
    assert r.source == "config"
    assert r.reason == core.JAR_MISSING


def test_ext_gaat_voor_lib(tmp_path):
    modules = _modules(tmp_path / "install")
    lib_jar = _jar(modules / "lib" / "configuration-1.4.1.jar")
    ext_jar = _jar(modules / "ext" / "configuration.jar")

    r = core.resolve_vendor_jar(env={"RINGBUSTOOL_HOME": str(tmp_path / "install")})

    assert r.path == ext_jar
    assert lib_jar in [c["path"] for c in r.candidates]


def test_plain_gaat_voor_versioned_in_dezelfde_map(tmp_path):
    modules = _modules(tmp_path / "install")
    _jar(modules / "lib" / "configuration-9.9.jar")
    plain = _jar(modules / "lib" / "configuration.jar")

    r = core.resolve_vendor_jar(env={"RINGBUSTOOL_HOME": str(tmp_path / "install")})

    assert r.path == plain


def test_alle_kandidaten_staan_in_het_resultaat(tmp_path):
    modules = _modules(tmp_path / "install")
    _jar(modules / "ext" / "configuration.jar")
    _jar(modules / "lib" / "configuration-1.4.1.jar")
    _jar(modules / "lib" / "configuration-2.0.0.jar")

    r = core.resolve_vendor_jar(env={"RINGBUSTOOL_HOME": str(tmp_path / "install")})

    paths = [c["path"] for c in r.candidates]
    assert len(paths) == 3
    assert all(c["valid"] for c in r.candidates)
    assert r.source == "ringbustool_home"


def test_lege_omgeving_geeft_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "APP_LIB", str(tmp_path / "geen-app-lib"))
    r = core.resolve_vendor_jar(env={}, module_probes=())
    assert r.valid is False
    assert r.reason == core.JAR_MISSING
    assert r.candidates == []


def test_app_lib_is_laatste_redmiddel(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "APP_LIB", str(tmp_path / "app-lib"))
    jar = _jar(tmp_path / "app-lib" / "configuration-1.4.1.jar")

    r = core.resolve_vendor_jar(env={}, module_probes=())

    assert r.valid and r.path == jar and r.source == "app_lib"


def test_sha256_alleen_bij_geldige_kandidaat(tmp_path):
    modules = _modules(tmp_path / "install")
    _jar(modules / "ext" / "configuration.jar")
    bad = _jar(modules / "lib" / "configuration-0.1.jar", with_class=False)

    r = core.resolve_vendor_jar(env={"RINGBUSTOOL_HOME": str(tmp_path / "install")})

    bad_record = next(c for c in r.candidates if c["path"] == bad)
    good_record = next(c for c in r.candidates if c["path"] != bad)
    assert bad_record["sha256"] is None
    assert len(good_record["sha256"]) == 64


# ------------------------------------------------------------ repo-hygiëne --

def test_repo_bevat_geen_vendor_jars():
    """De enige jar met een configuration-naam is de synthetische fixture.

    De publieke repo mag geen EuroICC-bibliotheek bevatten; de fixture is
    expliciet allowlisted en bevat enkel een lege klassenaam.
    """
    import subprocess

    try:
        out = subprocess.run(["git", "ls-files", "*.jar"], cwd=FIXTURE.parents[2],
                             capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        pytest.skip("git niet beschikbaar")
        return
    if out.returncode != 0:
        pytest.skip("geen git-checkout")
        return

    allowed = {"tests/fixtures/fake-vendor.jar", "app/lib/jaxb-api.jar"}
    tracked = [line.strip() for line in out.stdout.splitlines() if line.strip()]
    offenders = [p for p in tracked if p not in allowed]
    assert offenders == [], f"vendor-jars in de repo: {offenders}"
    assert "tests/fixtures/fake-vendor.jar" in tracked
