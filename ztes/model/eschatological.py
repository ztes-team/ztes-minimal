"""[τ] The eschatological axis: judgment Sτ of a candidate on a prefix of the record.   Paper: §3.4.1, D2

    Sτ : Dτ × Ω → 𝔹     total and Boolean

judge(C, s, w) implements the criterion in step 3b. It reads κτ(C) (epistemic.project),
adds the supplied content w under its declared name, evaluates the body and checks that
the result is Boolean. For carried specifications Z₀ also requires the root checks.

D2 (ontology–admission separation): the criterion is a separate specification with its own
inputs. It does not repeat the ontology; it checks what an admitted value must satisfy,
whatever produced the candidate. It is judged on the same prefix Cⁿ as the realization.

S1.2 requires a Boolean on the declared product. Validation checks the declaration and
defaults for last, first and one. The author must establish totality of the body as well.
An evaluation error supplies no Boolean verdict.
"""
from . import types
from .epistemic import prepared, project
from .errors import SpecError, Undefined, where_of
from .language import evaluate
from .ontological import located


def judge(C, s, w):
    """[τ] Sτ on (C, ω): exactly one Boolean."""
    def run():
        """The judgment: the bindings of the criterion on Cⁿ, the candidate read by its declared type,
        and the body evaluated on them.
        """
        env = project(C, s)
        candidate = s["inputs"]["candidate"]
        env[candidate["name"]] = types.decode(candidate["type"], w)
        return evaluate(s["body"], env, prepared(s).ns)
    try:
        r = located(s, run)
    except Undefined as x:                                     # a breach of the criterion contract
        raise SpecError(f"{where_of(s)}: criterion is not total: {x}") from None
    if not isinstance(r, bool):
        raise SpecError(f"{where_of(s)}: criterion contract: the result must be a Boolean, got {r!r}")
    return r
