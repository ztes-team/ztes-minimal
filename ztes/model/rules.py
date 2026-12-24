"""The rules of docs/language.md behind the messages of `check`, the validator and τ_root.

Every message about a malformed system or specification ends with the rule it breaks, e.g.

    lower/criterion.v2: binding 'lower': a criterion binding with select last, first or one needs
    a default (τ is total) [rule L3-1]

so that the reader can look the rule up in the language reference, where it is explained with its
reason and the file that checks it. "L3" alone names the grammar of Layer 3 itself; "L3-1" a row of
the table "Rules beyond the grammar" of that layer. tests/test_language.py checks that every rule
named here is in the reference and that every message it provokes carries one.
"""
import re

# (pattern over the message, rule); the first pattern that matches gives the rule.
RULES = [
    (r"redefines", "L3-11"),
    (r"starts with an underscore", "L4-2"),
    (r"calls itself|defines a name twice", "L4-3"),
    (r"is not allowed|parameters must be plain names|exactly one top-level def|syntax error", "L4"),
    (r"(body function|library): .*uses undeclared", "L4-1"),
    (r"derived '[^']*' uses undeclared", "L2-3"),
    (r"where uses|a map may use only|a frozen binding may use only", "L3-4"),
    (r"a map needs a key|\"frozen\"|window", "L3-5"),
    (r"needs a default \(τ is total\)|returns \"boolean\" and is total|a criterion needs a candidate"
     r"|candidate type", "L3-1"),
    (r"an ontology is partial", "L3-2"),
    (r"requires", "L3-6"),
    (r"external|boundary ontology", "L3-7"),
    (r"carries specifications", "L3-8"),
    (r"without gaps|names the criterion|version must be|next version|phase 2 requires phase 1"
     r"|bound to criterion", "L3-9"),
    (r"body", "L3-10"),
    (r"^sources:", "L2-6"),
    (r"govern names", "L2-5"),
    (r"DESIGN\.md is missing", "L2-1"),
    (r"unknown step", "L2"),
    (r"\"from\" must name|does not decode|return type|is neither criterion nor ontology"
     r"|abstraction must be a name|malformed specification", "L3"),
]
_COMPILED = [(re.compile(p), r) for p, r in RULES]


def rule_of(message):
    """The rule a message reports, or None if it names none."""
    for pattern, rule in _COMPILED:
        if pattern.search(message):
            return rule
    return None


def ruled(message):
    """The message with the rule it breaks appended, once."""
    if "[rule " in message:
        return message
    rule = rule_of(message)
    return f"{message} [rule {rule}]" if rule else message
