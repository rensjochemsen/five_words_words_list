#!/usr/bin/env python3
"""Generate manifest.json and commit it alongside the matching word lists."""

import argparse
import hashlib
import json
from pathlib import Path


LANGUAGES = ("en-uk", "en-us", "nl-be", "nl-nl")
FIELDS = ("category", "word", "explanation")


def fingerprint(path):
    words = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(words, list) or not words:
        raise ValueError(f"{path.name} must contain a nonempty word list")
    digest = hashlib.sha256()
    for entry in words:
        if not isinstance(entry, dict) or not all(isinstance(entry.get(field), str) for field in FIELDS):
            raise ValueError(f"{path.name} contains an invalid entry")
        if not entry["word"].strip():
            raise ValueError(f"{path.name} contains an empty word")
        # Match the app by framing each UTF-8 field with its byte length.
        for field in FIELDS:
            data = entry[field].encode("utf-8")
            digest.update(f"{len(data)}:".encode("ascii"))
            digest.update(data)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", type=int, help="Release number greater than the previous release")
    args = parser.parse_args()
    if args.version <= 0:
        parser.error("The version must be positive")

    directory = Path(__file__).resolve().parent
    manifest_path = directory / "manifest.json"
    try:
        files = {}
        for language in LANGUAGES:
            for suffix in ("", "-pro"):
                name = f"words-{language}{suffix}.json"
                files[name] = fingerprint(directory / name)
        manifest = {"version": args.version, "files": files}
        if manifest_path.exists():
            previous = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest == previous:
                return
            if args.version <= previous["version"]:
                parser.error("Use a higher version for changed word lists")
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
