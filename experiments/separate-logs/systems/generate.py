"""Write the systems of study X33 (../DESIGN.md §2). Run from this directory: python generate.py"""
import sys
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from small import count, every, spec, system as write  # noqa: E402

system = partial(write, study="X33")
ENTRY = {"Entry": {"record": {"kind": "text"}}, "Payment": {"record": {"amount": "integer"}}}


def entries(*kinds):
    """A party that records these entries, one after the other."""
    c = {"KINDS": list(kinds)}
    return {"ontology.v1": spec("[ω] the next entry", ["k"], "{'kind': KINDS[k]} if k < len(KINDS) else None", returns="Entry", constants=c),
            "criterion.v1": spec("[τ] the next entry of this party", ["k"], "k < len(KINDS) and w['kind'] == KINDS[k]", candidate="Entry", constants=c)}


pay = spec("[ω] one payment of 1", ["k"], "{'amount': 1} if k == 0 else None", returns="Payment")

system("consent", "A payment after a grant of consent and its renewal", ENTRY, {**count("consent"), **every("consent", "Entry")},
       {"consent": entries("grant", "renewal"),
        "payment": {"ontology.v1": pay, "criterion.v1": spec("[τ] once, with a consent on record", ["k", "n_consent"],
                                                            "k == 0 and w['amount'] == 1 and n_consent > 0", candidate="Payment")}},
       {"events": 8}, """
The party grants its consent and later renews it. The payment needs a consent. The grant and the renewal are two coordinates with
the same effect on the verdict; only the place of the renewal shows which consent was in force (§4.3.4).
""")

RULES = {1: "n_party_1 > 0", 2: "n_party_1 > 0 and len(all_party_2) > 0 and all_party_2[-1]['kind'] == 'consent'"}
parties = {"party_1": entries("consent"), "party_2": entries("consent", "objection")}
reads = {**count("party_1"), **count("terms"), **every("party_2", "Entry")}

new = {"NEW": {"$specifications": ["payment/criterion.v2"]}}
system("terms-governed", "Terms as governance: a new version of the criterion", {**ENTRY, "Change": {"record": {"specifications": {"list": "specification"}}}}, reads,
       {**parties,
        "governor": {"ontology.v1": spec("[ω] once, version 2 of the criterion of payment", ["k"], "{'specifications': NEW} if k == 0 else None", returns="Change", constants=new),
                     "criterion.v1": spec("[τ] once, exactly version 2 of the criterion of payment", ["k"], "k == 0 and carried == [['payment', 'criterion', 2]]", candidate="Change",
                                          carried="[[s['abstraction'], s['role'], s['version']] for s in w['specifications']]")},
        "payment": {"ontology.v1": pay,
                    "criterion.v1": spec("[τ] terms 1: once, with the consent of the first party", ["k", "n_party_1"],
                                         f"k == 0 and w['amount'] == 1 and {RULES[1]}", candidate="Payment"),
                    "criterion.v2": spec("[τ] terms 2: also with a consent as the last entry of the second party", ["k", "n_party_1", "all_party_2"],
                                         f"k == 0 and w['amount'] == 1 and {RULES[2]}", candidate="Payment")}},
       {"events": 14}, """
The terms of a payment change once. Terms 1 need the consent of the first party. Terms 2 also need the consent of the second
party as its last entry; that party first consents and then objects. The change is a new version of the criterion, carried by an event of
`governor`. Each version declares only the streams that its rule reads (§4.2.7).
""")

system("terms-data", "Terms as data: one criterion that reads the version", ENTRY, reads,
       {**parties, "terms": entries("terms 2"),
        "payment": {"ontology.v1": pay,
                    "criterion.v1": spec("[τ] once, under the terms in force: 1, or 2 once they are published", ["k", "n_terms", "n_party_1", "all_party_2"],
                                         f"k == 0 and w['amount'] == 1 and (({RULES[2]}) if n_terms > 0 else ({RULES[1]}))", candidate="Payment")}},
       {"events": 14}, """
The payment of [`terms-governed`](../terms-governed/DESIGN.md) without a governing event. The terms are published on an ordinary stream, and one
fixed criterion applies the version in force. It must declare every stream that one of the versions may read.
""")
