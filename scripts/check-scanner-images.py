#!/usr/bin/env python3
"""Exit 1 when a scanner image pinned in github-actions-workflow-pro's scan.sh is behind upstream.

Why: scan.sh --container runs actionlint, zizmor, poutine, and gasa from images pinned by
tag and digest, so an agent never resolves a tag at run time. This check tells a maintainer
when a newer release tag exists, or when a pinned tag no longer has the pinned digest.

Usage:
  check-scanner-images.py    compare each IMAGE_* line in scan.sh with its registry

For each stale pin it prints the `tag@digest` to paste into scan.sh. After an update, set the
"Last checked" date above the pins and run the skill's validate path once. Needs the network.
"""

import json
import re
import sys
import urllib.request
from pathlib import Path

SCAN = Path(__file__).resolve().parents[1] / "plugins/devops/skills/github-actions-workflow-pro/scripts/scan.sh"
PIN = re.compile(r'^(IMAGE_[A-Z]+)="([^:"]+):([^@"]+)@(sha256:[0-9a-f]{64})"$', re.M)
ACCEPT = ", ".join((
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
))


def registry(image):
    """Return (api host, repository, token URL) for a ghcr.io or Docker Hub image name."""
    if image.startswith("ghcr.io/"):
        repo = image.removeprefix("ghcr.io/")
        return "ghcr.io", repo, f"https://ghcr.io/token?scope=repository:{repo}:pull"
    token = f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{image}:pull"
    return "registry-1.docker.io", image, token


def get(url, token=None, method="GET"):
    request = urllib.request.Request(url, method=method, headers={"Accept": ACCEPT})
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    return urllib.request.urlopen(request, timeout=30)


def version(tag):
    return tuple(int(part) for part in tag.split("."))


def main():
    pins = PIN.findall(SCAN.read_text())
    if not pins:
        print(f"scanner-images-check: no IMAGE_* pins found in {SCAN.name}")
        return 1
    stale = 0
    for name, image, tag, digest in pins:
        host, repo, token_url = registry(image)
        with get(token_url) as response:
            token = json.load(response)["token"]
        with get(f"https://{host}/v2/{repo}/tags/list?n=1000", token) as response:
            tags = [t for t in json.load(response)["tags"] if re.fullmatch(r"\d+\.\d+\.\d+", t)]
        newest = max(tags, key=version)
        with get(f"https://{host}/v2/{repo}/manifests/{newest}", token, "HEAD") as response:
            newest_digest = response.headers["Docker-Content-Digest"]
        if (newest, newest_digest) == (tag, digest):
            print(f"scanner-images-check: {name} {image}:{tag} is current")
            continue
        stale += 1
        reason = "newer tag" if newest != tag else "same tag, new digest"
        print(f'scanner-images-check: {name} is stale ({reason}); use {name}="{image}:{newest}@{newest_digest}"')
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
