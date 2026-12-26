"""Approved mascot artwork from the owner pack (Abshdy_Mascots_Approved_v108).

Each packaged image is one front-view crop of the owner's six-view turnaround sheet.
The procedural drawing in mascot_art stays as the fallback for anything the pack
does not cover, so a missing file can never blank the companion.
"""
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parent/"assets"/"mascots"
_VARIANT=re.compile(r"_v\d+(_[a-z])?$")


def _collapse(manifest):
    """Owner folders that ship alternate takes (coding_v2_a) describe one mode."""
    out={}
    for species,modes in manifest.items():
        clean={}
        for mode,relative in modes.items():
            clean.setdefault(_VARIANT.sub("",mode),relative)
        out[species]=clean
    return out


_MANIFEST={}
try:
    _MANIFEST=_collapse(json.loads((ROOT/"manifest.json").read_text(encoding="utf-8")))
except (OSError,ValueError):
    _MANIFEST={}

_ANCHORS={}
try:
    _ANCHORS=_collapse(json.loads((ROOT/"anchors.json").read_text(encoding="utf-8")))
except (OSError,ValueError):
    _ANCHORS={}

_CACHE={}

def species_assets(species):
    """Modes the owner pack ships for one species."""
    return _MANIFEST.get(species,{})

def has(species,form):
    return form in species_assets(species)

def asset_file(species,form):
    """Exact file for this species and mode, else that species' normal view."""
    modes=species_assets(species)
    name=modes.get(form) or modes.get("normal")
    return (ROOT/name) if name else None

def anchor(species,form):
    """Normalised (centre x, centre y, width) of the character's face screen."""
    modes=_ANCHORS.get(species,{})
    return tuple(modes.get(form) or modes.get("normal") or (0.5,0.42,0.3))

def pixmap(species,form):
    """QPixmap for the selection, or None when the pack has no artwork for it."""
    from PyQt6.QtGui import QPixmap
    path=asset_file(species,form)
    if path is None or not path.is_file():
        return None
    key=str(path)
    if key not in _CACHE:
        _CACHE[key]=QPixmap(key)
    pix=_CACHE[key]
    return None if pix.isNull() else pix

def coverage():
    """(species with artwork, total assets, species missing an artwork set)."""
    from mascot_catalog import SPECIES
    present=[s for s in SPECIES if species_assets(s)]
    return present,sum(len(v) for v in _MANIFEST.values()),[s for s in SPECIES if not species_assets(s)]

def distinct_artwork():
    """(selectable appearances, distinct drawings, per-animal breakdown).

    The catalog offers every mode for every animal, but the approved pack does
    not ship a drawing for all of them: a mode the pack lacks shows that
    animal's normal view. Counting selectable appearances alone would tell the
    user there are more drawings than the pack actually holds.
    """
    from mascot_catalog import SPECIES, FORMS
    per={}
    for species in SPECIES:
        paths={str(asset_file(species, mode)) for mode in FORMS}
        per[species]=(len(paths), len(FORMS))
    appearances=len(SPECIES)*len(FORMS)
    return appearances, sum(v[0] for v in per.values()), per
