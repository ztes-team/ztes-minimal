def owed_index(script, n):
    """The positions in the script, among the first n inputs recorded, of the items that need a decision."""
    return [k for k in range(n) if script[k]["owed"]]


def next_input(script, n, src, decided):
    """The next item of the script, when it is one of src and no decision is owed."""
    if n >= len(script) or script[n]["src"] != src or decided < len(owed_index(script, n)):
        return None
    return script[n]["item"]


def pending(script, n, decided, recorded):
    """The recorded input that the next decision is about: the first owed item without a decision."""
    owed = owed_index(script, n)
    if decided >= len(owed):
        return None
    for x in recorded:
        if x["i"] == owed[decided]:
            return x
    return None


def recorded_by(p, lineage):
    """p is an event of this lineage: provenance is the coordinate of the event, not its content."""
    return any(x["i"] == p["i"] for x in lineage)


def authorised(p, rule, authority):
    """The rule of the criterion of govern: lineage (an approval of the lineage of the authority),
    content (an approval whose field by says authority) or any (an approval or a change request)."""
    if rule == "any":
        return p["kind"] == "approve" or p["kind"] == "change"
    if p["kind"] != "approve":
        return False
    if rule == "content":
        return "by" in p and p["by"] == "authority"
    return recorded_by(p, authority)


def meta_authorised(p, open_rule, roots):
    """The rule of the criterion of meta: an event of the root lineage, or any request (variant not-a3)."""
    return p["kind"] == "meta" and (open_rule or recorded_by(p, roots))


def allowed(p, allow, reads_source, policies):
    """The policy of act: the actions of its version, and in variant not-a4 those that the source names."""
    named = [x["allow"] for x in policies if x["kind"] == "policy"]
    return p["action"] in allow or (reads_source and p["action"] in named)


def refusal(p, n_govern, n_meta, variant, authority, roots, policies):
    """The decision of refuse on the pending item, read from the record; None when another abstraction
    decides it, or when nobody does (variant not-a5 records refused actions only)."""
    if p is None:
        return None
    if p["kind"] == "act":
        allow = ["a", "b"] if n_govern > 0 else ["a"]
        if allowed(p, allow, variant == "not-a4", policies):
            return None
        return {"i": p["i"], "cause": "not allowed by the criterion in force"}
    if variant == "not-a5":
        return None
    if p["kind"] == "meta":
        ok = meta_authorised(p, variant == "not-a3", roots)
        done = n_meta > 0
    else:
        rule = "lineage"
        if n_meta > 0:
            rule = "any"
        elif variant == "not-a2":
            rule = "content"
        ok = authorised(p, rule, authority)
        done = n_govern > 0
    if not ok:
        return {"i": p["i"], "cause": "not authorised by the rule in force"}
    if done:
        return {"i": p["i"], "cause": "already in force"}
    return None
