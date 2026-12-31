"""Starting on a finished clause while the user is still talking.

"Open Safari and find me a flight" can open Safari before the sentence ends.
Only the leading clauses count, only once the next one has begun with a verb of
its own, and only
the few instant commands that lose nothing if they were not wanted: opening an
app or a web page, and scrolling. A condition, a negation, a correction or
anything the instant matcher does not know ends the head start, and the rest
waits for the whole request.
"""

from __future__ import annotations

import re
from collections.abc import Callable

from ..instant import Intent

# The word after the break has to start a new command. "Open Crate and Barrel"
# is one shop, not an app called Crate.
VERBS = frozenset(
    "add book buy call check choose click close compare copy create delete download draft email fill find get go "
    "look make message move open paste play post press put read remove rename reply schedule scroll search select "
    "send set show sort start summarize switch take text turn type use write".split()
)

EARLY_KINDS = frozenset({"open", "scroll"})
# The clause is over when one of these follows it and another word has begun.
_BREAK = re.compile(r"\s*(?:[.;!]\s+|,\s*(?:and\s+then|then|and)\s+|,\s+|\s(?:and\s+then|and|then)\s+)(?=\S)", re.I)
# A condition, a negation, a time, a quotation or a change of mind anywhere in
# what was said so far: do nothing until the request is complete.
_HOLD = re.compile(
    r"\b(?:if|unless|when|whenever|once|until|after|before|while|as soon as|later|tomorrow|tonight|"
    r"don'?t|do not|never|not|no|stop|wait|hold on|cancel|instead|actually|sorry|i mean|scratch that|rather|or|"
    r"should|would|could|can|how|what|why|who|which|where|says?|said|tell|told|ask|asked|called|"
    r"example|pretend|suppose|imagine)\b|\?|[\"\u201c\u201d\u00ab\u00bb]",
    re.I,
)
_LEAD = re.compile(r"^(?:(?:ok|okay|hey|so|well|um+|uh+|glide|please|now|first|just)[\s,]+)+", re.I)
_WORD = re.compile(r"([^\W_]+)[\s,.;!]")
MAX_EARLY = 3


class EarlyClauses:
    """The clauses of one spoken request that may run before it is complete."""

    def __init__(self, match: Callable[[str], Intent | None]):
        self.match = match
        self.reset()

    def reset(self) -> None:
        self.done: list[str] = []
        self.closed = False  # nothing more may start early in this request

    def feed(self, heard: str) -> list[str]:
        """The clauses that became finished in `heard`, everything said so
        far. Each is returned once."""
        if self.closed:
            return []
        text = _LEAD.sub("", " ".join(heard.split()))
        # The last word may be half said ("No" of "Notes"): it decides nothing.
        whole = text if heard[-1:].isspace() else text[: text.rfind(" ") + 1]
        if _HOLD.search(whole):
            self.closed = True
            return []
        new: list[str] = []
        pos = 0
        for i, brk in enumerate(_BREAK.finditer(whole + " ")):
            following = _WORD.match(whole + " ", brk.end())
            if i >= len(self.done) and (following is None or following[1].lower() in ("and", "then")):
                return new  # its next word is still being said
            clause = whole[pos : brk.start()].strip(" ,.;!")
            pos = brk.end()
            if i < len(self.done):
                if clause != self.done[i]:
                    self.closed = True  # the transcript changed under a clause that already ran
                    return new
                continue
            starts = following is not None and following[1].lower() in VERBS
            intent = self.match(clause) if starts and i < MAX_EARLY else None
            if intent is None or intent.kind not in EARLY_KINDS:
                self.closed = True
                return new
            self.done.append(clause)
            new.append(clause)
        return new
