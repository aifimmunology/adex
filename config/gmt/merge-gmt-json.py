"""Merge local MSigDB JSON bundles into one JSON file, preserving structure.

MSigDB JSON: {set_name: {geneSymbols: [...], msigdbURL: str, ...}, ...}

Sets deduplicated by name (h.all has no overlap with c2.all, but guard anyway).
"""

import json

INPUTS = [
    "c2.all.v2026.1.Hs.json",
    "h.all.v2026.1.Hs.json",
]

OUTPUT = "msigdb-all-pathways.json"


def main() -> None:
    sets = {}  # name -> full record
    for path in INPUTS:
        with open(path) as f:
            data = json.load(f)
        n_new = 0
        for name, rec in data.items():
            if name in sets:
                continue
            sets[name] = rec
            n_new += 1
        print(f"{path}: +{n_new} new sets (total {len(sets)})")

    with open(OUTPUT, "w") as f:
        json.dump(sets, f, indent=2)
    print(f"Wrote {len(sets)} gene sets to {OUTPUT}")


if __name__ == "__main__":
    main()
