"""Configuratie, sessie, CLI-contract en diepe scan."""
import json
import os
import subprocess
import sys
import threading
import zipfile
from pathlib import Path

import core

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "fake-vendor.jar"
CLI = ROOT / "app" / "zenix_cli.py"


def _jar(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(core.VENDOR_JAR_CLASS, b"\xca\xfe\xba\xbe")
    return str(path)


# ------------------------------------------------------------- configuratie --

def test_config_roundtrip(tmp_path):
    cfg = tmp_path / "config.json"
    core.save_config({"vendor_jar": "/x/y.jar", "iets": 1}, path=str(cfg))
    assert core.load_config(str(cfg)) == {"vendor_jar": "/x/y.jar", "iets": 1}


def test_set_vendor_jar_maakt_absoluut_pad(tmp_path):
    cfg = tmp_path / "config.json"
    jar = _jar(tmp_path / "install" / "ext" / "configuration.jar")
    saved = core.set_vendor_jar(str(jar), path=str(cfg))
    assert saved == os.path.abspath(jar)
    assert core.load_config(str(cfg))["vendor_jar"] == saved


def test_corrupte_config_is_lege_dict(tmp_path):
    cfg = tmp_path / "config.json"
    cfg.write_text("{dit is geen json", encoding="utf-8")
    assert core.load_config(str(cfg)) == {}


def test_forget_laat_andere_sleutels_staan(tmp_path):
    cfg = tmp_path / "config.json"
    core.save_config({"vendor_jar": "/x.jar", "taal": "nl"}, path=str(cfg))
    assert core.forget_vendor_jar(path=str(cfg)) is True
    assert core.load_config(str(cfg)) == {"taal": "nl"}


def test_config_wint_van_automatische_detectie(tmp_path):
    cfg = tmp_path / "config.json"
    install = tmp_path / "install"
    _jar(install / "ringbustool" / "modules" / "ext" / "configuration.jar")
    chosen = _jar(tmp_path / "chosen" / "configuration.jar")
    core.save_config({"vendor_jar": chosen}, path=str(cfg))

    r = core.resolve_vendor_jar(config=core.load_config(str(cfg)),
                                env={"RINGBUSTOOL_HOME": str(install)})

    assert r.valid and r.path == chosen and r.source == "config"


# ------------------------------------------------------------------ sessie --

def test_sessie_valideert_eenmalig(tmp_path, monkeypatch):
    jar = _jar(tmp_path / "configuration.jar")
    calls = {"n": 0}
    real = core.validate_vendor_jar

    def tel(path):
        calls["n"] += 1
        return real(path)

    monkeypatch.setattr(core, "validate_vendor_jar", tel)
    session = core.VendorJarSession(config={"vendor_jar": jar}, env={})

    assert calls["n"] == 1
    for _ in range(3):
        assert session.ensure() is True
    assert calls["n"] == 1, "conversies mogen de jar niet opnieuw valideren"

    session.refresh()
    assert calls["n"] == 2


def test_sessie_refresh_negeert_ongeldige_keuze(tmp_path):
    install = tmp_path / "install"
    _jar(install / "ringbustool" / "modules" / "ext" / "configuration.jar")
    bad = str(tmp_path / "verdwenen.jar")
    session = core.VendorJarSession(config={"vendor_jar": bad},
                                    env={"RINGBUSTOOL_HOME": str(install)})

    assert session.resolution.valid is False
    resolution = session.refresh(ignore_config=True)
    assert resolution.valid is True
    assert resolution.source == "ringbustool_home"


# --------------------------------------------------------------------- CLI --

def _cli(args, home):
    env = dict(os.environ)
    env["XDG_CONFIG_HOME"] = str(home)
    env.pop("ZENIX_VENDOR_JAR", None)
    env.pop("RINGBUSTOOL_HOME", None)
    return subprocess.run([sys.executable, str(CLI)] + args, capture_output=True,
                          text=True, env=env, timeout=60)


def test_cli_selftest_met_geldige_jar(tmp_path):
    out = _cli(["selftest", "--vendor-jar", str(FIXTURE)], tmp_path)
    data = json.loads(out.stdout)
    assert data["valid"] is True
    assert data["source"] == "env"
    assert data["vendor_jar"] == str(FIXTURE)
    assert out.returncode != 2


def test_cli_selftest_ongeldige_jar_exit_2(tmp_path):
    bad = tmp_path / "configuration.jar"
    bad.write_bytes(b"geen zip")
    out = _cli(["selftest", "--vendor-jar", str(bad)], tmp_path)
    data = json.loads(out.stdout)
    assert out.returncode == 2
    assert data["valid"] is False
    assert data["error_code"] == "VENDOR_JAR_INVALID"


def test_cli_zonder_jar_exit_2_en_code(tmp_path):
    out = _cli(["selftest"], tmp_path)
    data = json.loads(out.stdout)
    assert out.returncode == 2
    assert data["error_code"] == "VENDOR_JAR_MISSING"
    assert "RingBus Tool" in data["message"]


def test_cli_conversie_zonder_jar_exit_2(tmp_path):
    src = tmp_path / "Project.rbtproject"
    src.write_bytes(b"x")
    out = _cli(["to-xlsx", str(src)], tmp_path)
    assert out.returncode == 2
    assert json.loads(out.stderr)["error_code"] == "VENDOR_JAR_MISSING"
    assert not (tmp_path / "Project - elementen.xlsx").exists()


# -------------------------------------------------------------- diepe scan --

def test_scan_vindt_installatie(tmp_path):
    jar = _jar(tmp_path / "a" / "bb" / "cc" / "ringbustool" / "modules"
               / "ext" / "configuration.jar")

    result = core.scan_for_vendor_jars(roots=[str(tmp_path)], max_depth=6)

    assert result.found == [jar]
    assert result.scanned > 0
    assert not result.timed_out and not result.cancelled


def test_scan_respecteert_dieptegrens(tmp_path):
    _jar(tmp_path / "a" / "bb" / "cc" / "dd" / "ringbustool" / "modules"
         / "ext" / "configuration.jar")

    result = core.scan_for_vendor_jars(roots=[str(tmp_path)], max_depth=3)

    assert result.found == []


def test_scan_stopt_bij_timeout(tmp_path):
    _jar(tmp_path / "a" / "ringbustool" / "modules" / "ext" / "configuration.jar")
    ticks = iter([0, 0, 100])  # deadline=90; derde meting is te laat

    result = core.scan_for_vendor_jars(roots=[str(tmp_path)], max_depth=6,
                                       timeout=90, clock=lambda: next(ticks))

    assert result.timed_out is True


def test_scan_is_annuleerbaar(tmp_path):
    _jar(tmp_path / "a" / "ringbustool" / "modules" / "ext" / "configuration.jar")
    cancel = threading.Event()
    cancel.set()

    result = core.scan_for_vendor_jars(roots=[str(tmp_path)], max_depth=6,
                                       cancel=cancel)

    assert result.cancelled is True
