#!/usr/bin/env python3
"""Configure OctoPrint for Snapmaker Artisan Laser alongside 3D printing.

Uses only the Python standard library (no pip packages required).
Creates a dedicated laser printer profile, wraps your existing 3D-printer
Cancel / Pause / Resume GCODE scripts in Jinja2 conditionals so laser jobs
stay safe and preserve Z focus / G92 origin, adds a blue "• LASER" navbar
highlight for UI Customizer, and adds a Snapmaker status terminal filter.
"""

from __future__ import annotations

import argparse
import copy
import getpass
import json
import re
import sys
import urllib.error
import urllib.request


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
    return slug or "artisan_laser"


def api_request(
    base_url: str,
    api_key: str,
    path: str,
    method: str = "GET",
    payload: dict | None = None,
    timeout: int = 15,
) -> dict:
    url = f"{base_url.rstrip('/')}{path}"
    headers = {"X-Api-Key": api_key}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8", "replace")
        return json.loads(body) if body.strip() else {}


def build_laser_condition(profile_id: str) -> str:
    return (
        f'printer_profile.id == "{profile_id}" '
        f'or "laser" in printer_profile.name.lower()'
    )


def build_cancel_script(profile_id: str, existing_3d: str) -> str:
    cond = build_laser_condition(profile_id)
    fallback = existing_3d.strip() or (
        "; disable heaters and motors\n"
        "{% snippet 'disable_hotends' %}\n"
        "{% snippet 'disable_bed' %}\n"
        "M106 S0\n"
        "M84"
    )
    return (
        "; Always run laser safety shutoff (harmless no-op for 3D printing)\n"
        "M5\n"
        "M9\n"
        "M2000 L1 P1\n\n"
        f"{{% if {cond} %}}\n"
        "; Laser cancel: stay in place so Z focus height and G92 origin stay intact\n"
        "G90\n"
        "{% else %}\n"
        f"{fallback}\n"
        "{% endif %}"
    )


def build_pause_script(profile_id: str, existing_3d: str) -> str:
    cond = build_laser_condition(profile_id)
    fallback = existing_3d.strip() or "; default 3D pause"
    return (
        "; Always ensure laser is off on pause (harmless no-op for 3D printing)\n"
        "M5\n\n"
        f"{{% if {cond} %}}\n"
        "; Laser pause: turn off air pump, lock laser, stay at Z focus height\n"
        "M9\n"
        "M2000 L1 P1\n"
        "G90\n"
        "{% else %}\n"
        f"{fallback}\n"
        "{% endif %}"
    )


def build_resume_script(profile_id: str, existing_3d: str) -> str:
    cond = build_laser_condition(profile_id)
    fallback = existing_3d.strip() or "; default 3D resume"
    return (
        f"{{% if {cond} %}}\n"
        "; Laser resume: unlock laser and turn air pump back on\n"
        "M2000 L1 P0\n"
        "M8\n"
        "G90\n"
        "{% else %}\n"
        f"{fallback}\n"
        "{% endif %}"
    )


def build_laser_css(profile_id: str) -> str:
    return (
        f"/* Highlight OctoPrint navbar in blue when {profile_id} profile is selected */\n"
        f'body:has(#connection option[value="{profile_id}"]:checked) #navbar .navbar-inner {{\n'
        "  background: linear-gradient(90deg, #0b2545 0%, #134074 100%) !important;\n"
        "  border-bottom: 3px solid #38bdf8 !important;\n"
        "}\n"
        f'body:has(#connection option[value="{profile_id}"]:checked) #navbar .brand::after {{\n'
        '  content: "  •  LASER";\n'
        "  color: #38bdf8;\n"
        "  font-weight: 700;\n"
        "  font-size: 0.85em;\n"
        "}\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Configure OctoPrint with a Snapmaker Artisan Laser profile and laser-safe scripts."
    )
    parser.add_argument("--host", help="OctoPrint host or URL (default: prompt, e.g. octopi.local)")
    parser.add_argument("--api-key", help="OctoPrint API key (default: prompt)")
    parser.add_argument("--profile-name", help="Laser printer profile name (default: prompt, e.g. 'Artisan Laser')")
    parser.add_argument("--skip-css", action="store_true", help="Do not add UI Customizer laser navbar CSS")
    parser.add_argument("--dry-run", action="store_true", help="Print planned changes without applying them")
    args = parser.parse_args()

    host = args.host or input("OctoPrint host [octopi.local]: ").strip() or "octopi.local"
    base_url = host if host.startswith(("http://", "https://")) else f"http://{host}"

    api_key = args.api_key or getpass.getpass("OctoPrint API key: ").strip()
    if not api_key:
        print("Error: API key is required.", file=sys.stderr)
        return 1

    profile_name = (
        args.profile_name
        or input("Laser printer profile name [Artisan Laser]: ").strip()
        or "Artisan Laser"
    )
    profile_id = slugify(profile_name)

    try:
        settings = api_request(base_url, api_key, "/api/settings")
        profiles = api_request(base_url, api_key, "/api/printerprofiles").get("profiles", {})
    except urllib.error.URLError as e:
        print(f"Error connecting to {base_url}: {e}", file=sys.stderr)
        return 1

    default_profile = copy.deepcopy(profiles.get("_default", {}))
    gcode = settings.get("scripts", {}).get("gcode", {})

    # Avoid double-wrapping if already configured with our marker
    def already_wrapped(script: str) -> bool:
        return "M2000 L1 P1" in script and "{% if " in script

    new_gcode: dict[str, str] = {}
    if not already_wrapped(gcode.get("afterPrintCancelled", "")):
        new_gcode["afterPrintCancelled"] = build_cancel_script(profile_id, gcode.get("afterPrintCancelled", ""))
    if not already_wrapped(gcode.get("afterPrintPaused", "")):
        new_gcode["afterPrintPaused"] = build_pause_script(profile_id, gcode.get("afterPrintPaused", ""))
    if not already_wrapped(gcode.get("beforePrintResumed", "")):
        new_gcode["beforePrintResumed"] = build_resume_script(profile_id, gcode.get("beforePrintResumed", ""))

    filters = list(settings.get("terminalFilters", []))
    add_filter = not any(f.get("name") == "Suppress Snapmaker status" for f in filters)
    if add_filter:
        filters.append({"name": "Suppress Snapmaker status", "regex": r"(Recv:|<<<)\s+sys_staus:"})

    uic = settings.get("plugins", {}).get("uicustomizer")
    add_css = (not args.skip_css) and (uic is not None)
    new_css = ""
    if add_css:
        existing_css = uic.get("customCSS", "")
        laser_css = build_laser_css(profile_id)
        if f'value="{profile_id}"' not in existing_css:
            new_css = (existing_css.rstrip() + "\n\n" + laser_css).lstrip()
        else:
            add_css = False

    print(f"\nTarget OctoPrint: {base_url}")
    print(f"Laser profile:    {profile_name!r} (id: {profile_id!r}) — {'already exists' if profile_id in profiles else 'will create'}")
    print(f"GCODE scripts:    {list(new_gcode.keys()) or 'already wrapped (no change)'}")
    print(f"Terminal filter:  {'will add Suppress Snapmaker status' if add_filter else 'already present'}")
    print(f"UI Customizer:    {'will add blue laser navbar CSS' if add_css else 'skipped or already present'}")

    if args.dry_run:
        print("\n[dry-run] No changes were applied.")
        return 0

    if profile_id not in profiles:
        laser_profile = {
            "id": profile_id,
            "name": profile_name,
            "model": "Snapmaker Artisan (10W / 40W Laser)",
            "color": "blue",
            "volume": default_profile.get(
                "volume",
                {"formFactor": "rectangular", "origin": "lowerleft", "width": 400.0, "depth": 400.0, "height": 400.0},
            ),
            "heatedBed": False,
            "heatedChamber": False,
            "extruder": {"count": 1, "nozzleDiameter": 0.15, "sharedNozzle": False, "offsets": [[0.0, 0.0]]},
            "axes": default_profile.get("axes", {}),
        }
        api_request(base_url, api_key, "/api/printerprofiles", method="POST", payload={"profile": laser_profile})
        print(f"Created printer profile: {profile_name} ({profile_id})")

    patch: dict = {}
    if new_gcode:
        patch["scripts"] = {"gcode": new_gcode}
    if add_filter:
        patch["terminalFilters"] = filters
    if add_css:
        patch["plugins"] = {"uicustomizer": {"customCSS": new_css}}

    if patch:
        api_request(base_url, api_key, "/api/settings", method="POST", payload=patch)
        print("Updated OctoPrint settings.")

    print(f"\nDone! Reload OctoPrint and select {profile_name!r} in Connection -> Printer Profile.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
