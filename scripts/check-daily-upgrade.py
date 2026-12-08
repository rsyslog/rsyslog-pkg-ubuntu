#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Refuse an rsyslog Daily PPA version that is not strictly increasing."""
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request


def main(ppa, suite, candidate):
    owner = re.fullmatch(r"ppa:([a-z0-9][a-z0-9+.-]*)", ppa)
    if not owner or suite not in ("focal", "jammy", "noble"):
        raise ValueError("unrecognized PPA owner or Ubuntu suite")
    # Include source publications still awaiting a build or publication.
    root = "https://api.launchpad.net/1.0/"
    archive = root + f"~{owner[1]}/+archive/ubuntu/daily-stable"
    versions = set()
    for status in ("Published", "Pending"):
        args = {
            "ws.op": "getPublishedSources",
            "source_name": "rsyslog",
            "exact_match": "true",
            "distro_series": root + "ubuntu/" + suite,
            "status": status,
            "ws.size": "25",
        }
        next_page = archive + "?" + urllib.parse.urlencode(args)
        while next_page:
            if not next_page.startswith(archive + "?"):
                raise ValueError("unexpected Launchpad result-page URL")
            with urllib.request.urlopen(next_page, timeout=15) as result:
                data = json.load(result)
            for entry in data["entries"]:
                versions.add(entry["source_package_version"])
            next_page = data.get("next_collection_link")
    if not versions:
        raise ValueError(f"no current rsyslog source versions found for {suite}")
    for version in sorted(versions):
        if subprocess.run(["dpkg", "--compare-versions", candidate, "gt", version]).returncode:
            raise ValueError(f"{candidate} is not newer than {version} ({suite})")
    print(f"{candidate}: newer than {len(versions)} published or pending PPA version(s)")


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except (OSError, ValueError, TypeError, KeyError) as error:
        sys.exit(f"ERROR: {error}")
