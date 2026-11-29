"""Flatten Tasbee7's "hadith book" block format into plain items.

A chapter's `blocks` is a sequence of:
  {"head": {"n", "repeat", "audio", "short"}}  starts a new item
  {"p": [[text, flag], ...]}                   text runs; flag 1 marks the dhikr/dua wording
  {"tr": "...", "tl": "..."}                   English translation / transliteration
  {"src": "..."}                               full reference (takhrij)
Blocks before the first head are the chapter's introduction.
"""

from __future__ import annotations


def _text(runs: list) -> tuple[str, str]:
    full = "".join(r[0] for r in runs)
    wording = " ".join(r[0].strip() for r in runs if len(r) > 1 and r[1]).strip()
    return full, wording


def flatten_chapter(chapter: dict, audio_base: str | None = None) -> dict:
    intro: list[str] = []
    items: list[dict] = []
    cur: dict | None = None
    for b in chapter.get("blocks", []):
        if "head" in b:
            h = b["head"]
            cur = {"number": h.get("n"), "repeat": h.get("repeat", 1), "source_short": h.get("short"),
                   "text": "", "wording": "", "reference": None}
            if h.get("audio"):
                cur["audio"] = (audio_base or "") + h["audio"]
            items.append(cur)
        elif "p" in b:
            full, wording = _text(b["p"])
            if cur is None:
                intro.append(full)
            else:
                cur["text"] = (cur["text"] + "\n" + full).strip()
                cur["wording"] = (cur["wording"] + " " + wording).strip()
        elif "src" in b and cur is not None:
            cur["reference"] = b["src"] if not cur["reference"] else cur["reference"] + "\n" + b["src"]
        elif ("tr" in b or "tl" in b) and cur is not None:
            if b.get("tr"):
                cur["translation_en"] = b["tr"]
            if b.get("tl"):
                cur["transliteration"] = b["tl"]
    out = {k: v for k, v in chapter.items() if k != "blocks"}
    out["number"] = out.pop("n", None)
    if intro:
        out["introduction"] = "\n".join(intro)
    out["items"] = items
    return out
