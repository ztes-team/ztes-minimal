"""[R2] Deterministic verification replay from the record alone.     Paper: §4.2.6, Theorem B, Theorem C′

Replay inspects the original prefix at each zero-based position n. Both modes recover
the active versions, check coordinates and reapply the criterion to the recorded content.
For a boundary occurrence they check its type. For an external service they also check
the recorded input against the request computed on that prefix without calling the service.

R2 assumes recoverable invocation data (docs/substrate.md). Constructor checks provide
additional evidence for Valid. The default mode also recomputes internal contributions.
With judgments_only a recorded value can pass even if its realization would differ.
Of the eight controls in Table 5 (ztes defects), only full replay detects the third,
a colony whose draws were never recorded.

An execution event that carries specifications (governance.py) is checked as every execution
event, and in both modes also as specification events are: τ_root must admit what it carries, in
order, and its coordinate must list exactly that.
"""
import hashlib

from ..model import SpecError, judge, realize, types
from ..model.view import Index, Record
from . import events, lookups
from .governance import carry, refusal


# What each check protects (Table 5): the requirement that is lost when it fails.
LOST = (("S1.1 position", "R1"), ("S1.5 hash link", "R2"), ("genesis", "R1"),
        ("S1.3 specification address", "R2"), ("S1.3 specification not admissible", "R1"),
        ("S1.3 ontology version not active", "R1"), ("S1.3 criterion version not active", "R1"),
        ("S1.4 boundary", "R2"), ("S1.2/S1.4 realization", "R2"), ("S1.2 criterion is false", "R2"))


def lost(reason):
    """The requirement a failed check stands for: "R1" (governance) or "R2" (replay)."""
    for start, requirement in LOST:
        if reason.startswith(start):
            return requirement
    return "R2"                                                 # a specification that cannot be loaded or evaluated


def _require(condition, reason):
    """Replay is part of the protocol, including under python -O."""
    if not condition:
        raise AssertionError(reason)


def check(P, e, judgments_only=False):
    """Verify one event against its prefix. A failed check raises AssertionError."""
    _require(isinstance(e, dict) and e.keys() == {"coord", "payload"}, "malformed event")
    c, payload = e["coord"], e["payload"]
    _require(isinstance(c, dict), "malformed coordinate")
    _require(type(c.get("n")) is int and c["n"] == len(P), "S1.1 position in the shared order")
    _require(c["prev"] == events.link(P), "S1.5 hash link to the preceding event")

    if not P or c["kind"] == "genesis":
        _require(not P and e == events.genesis(), "genesis must be the fixed first event")
        return

    if c["kind"] == "spec":
        expected = events.spec_event(P, payload, prev=c["prev"])["coord"]
        _require(c["addr"] == expected["addr"], "S1.3 specification address")
        # Canonical JSON distinguishes true and 1, unlike Python equality.
        _require(types.canon(c) == types.canon(expected), "S1.3 specification coordinate differs from its payload")
        why = refusal(P, payload)
        _require(why is None, f"S1.3 specification not admissible under τ_root: {why}")
        return

    _require(c["kind"] == "exec", "unknown event kind")
    a = c["abstraction"]
    _require(c["ontology"] == lookups.active(P, a, "ontology"), "S1.3 ontology version not active in Cⁿ")
    _require(c["criterion"] == lookups.active(P, a, "criterion"), "S1.3 criterion version not active in Cⁿ")
    o = lookups.load(P, c["ontology"])
    if o.get("boundary"):                                           # §5.2: the occurrence is the evidence
        w = realize(P, o, types.decode(o["returns"], payload))
        _require(types.canon(w) == types.canon(payload), "S1.4 boundary occurrence does not have its declared type")
        if "external" in o:
            from ..model.ontological import external_input
            given = types.canon(payload["input"])
            _require(given == types.canon(external_input(P, o)), "S1.4 external input is not the one its body gives")
            _require(payload["input_sha256"] == hashlib.sha256(given.encode()).hexdigest(), "S1.4 external input digest")
    elif judgments_only:
        w = payload                                                # no re-derivation of this candidate
    else:
        w = realize(P, o)                                          # 3a [ω]
        if w is not None:
            w = carry(P, o, w)[0]
        if w is None or types.canon(w) != types.canon(payload):
            raise AssertionError(f"S1.2/S1.4 realization gives {w}, record has {payload}")
    _require(w is not None and judge(P, lookups.load(P, c["criterion"]), w),
             "S1.2 criterion is false on replay")                    # 3b [τ]
    _, carries, why = carry(P, o, payload, bind=False)
    _require(why is None, f"S1.3 carried specification not admissible under τ_root: {why}")
    expected = events.exec_event(P, a, c["ontology"], c["criterion"], payload, c["prev"], carries)["coord"]
    _require(types.canon(c) == types.canon(expected), "S1.3 the coordinate does not list what the payload carries")


def verify(C, judgments_only=False):
    """[R2] Replay a prefix and return (position, reason) for every failed check.

    Build the index only after checking each event. Later coordinates cannot shadow a
    specification in an earlier prefix. Keep the original positions and links for diagnostics.
    """
    prefix, index, errors = [], Index(), []
    for n, e in enumerate(C):
        try:
            check(Record(prefix, n, index), e, judgments_only)
            index.add(n, e)
        except (AssertionError, KeyError, SpecError, TypeError, ValueError, IndexError, AttributeError) as x:
            errors.append((n, str(x)))
        prefix.append(e)
    return errors
