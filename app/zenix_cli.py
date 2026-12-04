#!/usr/bin/env python3
"""ZENiX Bridge — CLI (Linux, Docker, Pi).

    zenix_cli.py to-xlsx    <project.rbtproject> [out.xlsx]
    zenix_cli.py to-project <werkboek.xlsx>      [out.rbtproject]
    zenix_cli.py xlsx-to-project <werkboek.xlsx> [out.rbtproject]   # alias van to-project
    zenix_cli.py keys                       # welke sleutels zijn geladen
    zenix_cli.py read-key  [project]        # sleutel(s) uit de HASP-dongle
    zenix_cli.py selftest

Opties (overal):
    --vendor-jar PATH    gebruik deze RingBus Tool-bibliotheek (wint van config)

Exitcodes: 0 ok · 1 conversiefout · 2 configuratiefout (vendor-jar ontbreekt/ongeldig)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core


def out_name(path, suffix):
    stem, _ = os.path.splitext(path)
    return f"{stem}{suffix}"


def split_vendor_arg(args):
    """Haal --vendor-jar PATH uit de argumenten; de rest blijft ongewijzigd."""
    rest, jar, i = [], None, 0
    while i < len(args):
        if args[i] == "--vendor-jar":
            if i + 1 >= len(args):
                raise SystemExit("--vendor-jar verwacht een pad")
            jar = args[i + 1]
            i += 2
            continue
        if args[i].startswith("--vendor-jar="):
            jar = args[i].split("=", 1)[1]
            i += 1
            continue
        rest.append(args[i])
        i += 1
    return rest, jar


def _env(jar):
    env = dict(os.environ)
    if jar:
        env["ZENIX_VENDOR_JAR"] = jar
    return env


def resolve(jar):
    return core.resolve_vendor_jar(config=core.load_config(), env=_env(jar))


def _fail(resolution):
    print(json.dumps({"error_code": core.error_code(resolution.reason),
                      "reason": resolution.reason,
                      "path": resolution.path,
                      "source": resolution.source,
                      "message": core.message_for(resolution.reason)},
                     ensure_ascii=False), file=sys.stderr)
    return 2


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    args, jar = split_vendor_arg(argv)
    if jar:
        # Procesbreed, zodat ook de interne conversiepaden dezelfde jar gebruiken.
        os.environ["ZENIX_VENDOR_JAR"] = os.path.abspath(jar)
    if not args:
        print(__doc__)
        return 2
    cmd, rest = args[0], args[1:]

    if cmd == "selftest":
        resolution = resolve(jar)
        info = {"java": None, "jars": [], "keys": len(core.load_keys()),
                "vendor_jar": resolution.path, "source": resolution.source,
                "valid": resolution.valid, "reason": resolution.reason,
                "candidates": len(resolution.candidates)}
        if not resolution.valid:
            info["error_code"] = core.error_code(resolution.reason)
            info["message"] = core.message_for(resolution.reason)
            print(json.dumps(info, ensure_ascii=False))
            return 2
        try:
            info["java"] = core.java_exe()
            info["jars"] = [[os.path.basename(j), os.path.exists(j)]
                            for j in core.jars()]
        except core.VendorJarError as e:
            info["error"] = str(e)
            print(json.dumps(info, ensure_ascii=False))
            return 2
        except Exception as e:
            info["error"] = str(e)
        info["java_check"] = (core.java_check() if info["java"] and info["jars"]
                              else [False, "geen jars"])
        print(json.dumps(info, ensure_ascii=False))
        good = (info.get("java") and info.get("jars") and "error" not in info
                and all(x[1] for x in info["jars"]) and info["java_check"][0])
        return 0 if good else 1

    if cmd in ("to-xlsx", "to-project", "xlsx-to-project"):
        resolution = resolve(jar)
        if not resolution.valid:
            return _fail(resolution)
        if not rest:
            print(__doc__)
            return 2
        src = rest[0]
        try:
            if cmd == "to-xlsx":
                dst = rest[1] if len(rest) > 1 else out_name(src, " - elementen.xlsx")
                info = core.project_to_xlsx(src, dst,
                                            progress=lambda m: print(m, file=sys.stderr))
            else:
                dst = (rest[1] if len(rest) > 1
                       else out_name(src, " - aangepast.rbtproject"))
                info = core.xlsx_to_project(src, dst,
                                            progress=lambda m: print(m, file=sys.stderr))
        except core.VendorJarError as e:
            print(json.dumps({"error_code": "VENDOR_JAR_INVALID", "message": str(e)},
                             ensure_ascii=False), file=sys.stderr)
            return 2
        except Exception as e:
            print(f"Fout: {str(e) or e.__class__.__name__}", file=sys.stderr)
            return 1
        print(json.dumps(info, ensure_ascii=False))
        return 0

    if cmd == "keys":
        ks = core.load_keys()
        print(json.dumps({"count": len(ks), "ids": [core.key_id(k) for k in ks],
                          "file": core.keys_file()}, ensure_ascii=False))
        return 0

    if cmd == "read-key":
        proj = rest[0] if rest else None
        keys = core.read_dongle(proj)
        path, n = core.add_keys(keys)
        print(json.dumps({"found": len(keys), "new": n, "file": path}, ensure_ascii=False))
        return 0

    print(__doc__)
    return 2


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1:]))
    except core.VendorJarError as e:
        print(f"Fout: {e}", file=sys.stderr)
        raise SystemExit(2)
    except RuntimeError as e:
        print(f"Fout: {e}", file=sys.stderr)
        raise SystemExit(1)
