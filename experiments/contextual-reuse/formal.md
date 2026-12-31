# Contextual reuse in S1

This is the text of §5.4 of version 8 of the base paper, *A Calculus of Execution for Interacting Binary Relations*, on the reuse of a computation. The numbers in brackets refer to its list of references.

**Contextual reuse and the admission record.** A derivation retrieved by analogy suggests a plan [81]. A cached value raises a different question. Does the evidence at the target warrant the same answer? A third question concerns the record. If two computations give different answers, can they nevertheless induce the same local update? We separate these questions at the interface of Axiom 0.

Fix a valid prefix C, a live bound invocation i with its parameters, active versions a = active(C), the external inputs and a finite observation index k under an agreed observation convention. Write u for these data. The realization reports z = Pending or z = Completed(w). The full observation Oᵤ(z) is Pending in the first case and the pair (Completed(w), τᵢ,ₐ(C,w)) in the second. It retains the content of rejected proposals. The criterion is never called on Pending. An evaluation error lies outside this interface. Pending alone entails neither reachability nor impossibility in Definition 6.

**Remark (sufficiency of a key).** Let f be the observation exported by a subcomputation on a family D of inputs, and let κ be a key computed from admissible evidence. By §4.3.4, a unique map g on κ(D) satisfies f = g ∘ κ precisely when

**κ(u) = κ(v)   ⇒   f(u) = f(v)     for all u, v ∈ D.**

The target f specifies which distinctions matter. For a partial function it includes definedness. For an observation at k it includes the status at k. Omitting several inputs requires the implication for the retained view as a whole. The criterion establishes sufficiency without giving an algorithm or a cost bound.

Suppose a read at u returns the value f(v) established at source v. Let H ⊆ D × D be the directed relation of permitted source and target pairs. Such reads are correct throughout H exactly when f(v) = f(u) for every (v,u) ∈ H. An additional guard may restrict H to a proper subset of the equal-key pairs. A valid store returns only faithful source values and permits a read only on evidence that the pair belongs to H. The target must revalidate any dependence on absence, order, the latest position, evidence addresses and active versions. A stale entry may remain if it cannot be read.

**Proposition 21 (preservation under local substitution).** Fix u as above. Use the same effective total criterion and the same coherent constructor Rec in both evaluations. At the specified observation, group each realization into a finite acyclic graph of deterministic blocks with common typed output ports. Internal auxiliary work belongs to its block. The ports expose every effect a consumer can observe, including control decisions and the terminal status with its content, if any. An inactive branch has a separate tag, distinct from Pending. Both realizations respect their declared views and leave the record unchanged until admission.

Let rⱼ be the reference value at port j. In the transformed graph let P′ⱼ be the ordered list of predecessors of j, F′ⱼ its operation and bⱼ its fixed inputs and warranted private data. Write r[P′ⱼ] for the tuple of reference values at these predecessors. For each port assume the local equation below on these inputs. For a changed block it must be justified by its own contract.

**F′ⱼ(r[P′ⱼ], bⱼ) = rⱼ.**

Then the two evaluations give the same full observation and the same successor prefix.

**Proof.** Proceed in topological order of the transformed graph. At a source the equation uses only the fixed inputs and private data. Once each predecessor of j supplies its reference value, the equation yields rⱼ. This proves equality at every port, including the terminal one. Thus the statuses agree and, on completion, so does w. The common criterion then gives the same verdict. By Proposition 1 both evaluations leave C unchanged or both append Rec(i,C,w). ∎

For a retained operation with unchanged inputs the equation is immediate. For a cache hit it follows from the condition on keys and the store invariant. For a pattern, bind its roles to evidence visible at the target and show that the resulting plan preserves the specified output, including any observable priority among alternatives. A certified anti-pattern can replace only the claim it establishes on the covered family. Excluding a proposal does not turn a completed rejection into Pending. Publishing a pattern requires a separate admission.

**Corollary 14 (equality of the local record).** For fixed u let Eᵤ(z) be the successor prefix prescribed by Proposition 1 on a typed interface output z. Put Jᵤ(z) = Emit(w) for z = Completed(w) with τᵢ,ₐ(C,w) true, and Jᵤ(z) = NoEvent otherwise. The tags are disjoint. For any two such outputs,

**Eᵤ(z) = Eᵤ(z′)   ⇔   Jᵤ(z) = Jᵤ(z′).**

**Proof.** Two NoEvent tags leave C unchanged. Equal Emit tags yield the same event by determinism of Rec. Conversely, equal successor prefixes have equal lengths, so either both sides append or neither does. If both append, their last events agree. Applying cand recovers the same w by S1.2. ∎

The equivalence follows directly from the admission rule. Equality of successor prefixes is weaker than equality of full observations. Pending and a rejected completion leave the same record. Conversely, if two distinct contents would both pass, the append decision alone cannot distinguish their records. These comparisons range over inputs to the admission rule. They do not assign two outcomes to one deterministic realization.

**Successive invocations.** Pair calls, observations and external inputs in order from a common prefix. Establish the store invariant initially and preserve it after every step, including waiting and rejection. If the local equations hold at each common prefix, induction using Proposition 21 gives identical records after every pair. A change of branch can require new dependencies even when its result is unchanged. Even a summary sufficient for all current questions can fail to determine its own update (§8.7). Agreement at a logical observation gives no guarantee at a physical deadline.

**Relation to prior work.** The condition on keys has the form of view determinacy [138, 142]. Selective and verified memoization establish agreement with reference evaluation under their respective memory disciplines [139,140]. Incremental computation similarly compares a reused computation with a fresh execution [141]. Here the question is which of these guarantees must reach the independently specified judgment in S1. Proposition 21 gives sufficient local conditions for full agreement. Corollary 14 characterizes exactly the information retained by one admission.

In the payment example [82], two runs used the same rules and the same sequence of 16 calls after initialization. Indexing a filter reduced its predicate evaluations from 11 to 3 while preserving every observed status, proposal and successive prefix. Across different prefixes in either run, a proposal to transfer 50 units between the same two accounts was rejected and then accepted after supervisory approval. The content alone therefore fails as a key for the verdict. The companion study gives the traces and finite checks. These counts concern one predicate.

## Sources

[81] [Veloso and Carbonell, Derivational analogy in PRODIGY](https://doi.org/10.1023/A:1022686910523).

[82] ZTES Minimal, version 0.1.7, this repository.

[138] W. Fan, F. Geerts, L. Zheng, View determinacy for preserving selected information in data transformations, Inf. Syst. 37 (1) (2012) 1–12. [DOI](https://doi.org/10.1016/j.is.2011.09.001)

[139] U.A. Acar, G.E. Blelloch, R. Harper, Selective memoization, ACM SIGPLAN Not. 38 (1) (2003) 14–25. [DOI](https://doi.org/10.1145/640128.604133)

[140] S. Wimmer, S. Hu, T. Nipkow, Verified memoization and dynamic programming, in: J. Avigad, A. Mahboubi (Eds.), Interactive Theorem Proving, Lecture Notes in Computer Science, vol. 10895, Springer, 2018, pp. 579–596. [DOI](https://doi.org/10.1007/978-3-319-94821-8_34)

[141] M.A. Hammer, J. Dunfield, K. Headley, N. Labich, J.S. Foster, M. Hicks, D. Van Horn, Incremental computation with names, in: Proc. 2015 ACM SIGPLAN Int. Conf. Object-Oriented Programming, Systems, Languages, and Applications, ACM, 2015, pp. 748–766. [DOI](https://doi.org/10.1145/2814270.2814305)

[142] A. Nash, L. Segoufin, V. Vianu, Views and queries: determinacy and rewriting, ACM Trans. Database Syst. 35 (3) (2010) 1–41. [DOI](https://doi.org/10.1145/1806907.1806913)

## Supplementary accounting for the business examples

### Counting omitted work once

Consider a finite reference ledger Ω of labelled work occurrences. Repeated work at distinct requests retains distinct labels. Let W be an additive nonnegative reference weight. Let R and M mark work avoided by certified omissions and reuse. Either mark may have several justifications. When the actual retained labels are exactly Ω ∖ (R ∪ M), retained weights agree, and K accounts for all additional work in the same unit, disjoint decomposition gives

**W₁ = W(Ω) − W(R) − W(M ∖ R) + K.**

A general check uses sets L₀, Lᵣ, Lₘ and Lᵣₘ of reference labels retained in four executions. For L₀ = Ω put R = Ω ∖ Lᵣ and M = Ω ∖ Lₘ. If the combined retained set differs from I = Lᵣ ∩ Lₘ, add W(Lᵣₘ ∖ I) − W(I ∖ Lᵣₘ). Include unpaired new work in K and changes of retained weights separately. The intersection condition is testable on a labelled workload.

### Four readings of the same eight claims

In the scaling systems, an obligation is a pair consisting of a claim and a sequence of payment tiers. Suppressing precedents before registration creates the two control systems. We replay each record under its own rules. For each admitted plan we independently re-evaluate the ontology and the criterion once on the recorded prefix and count calls to the graph checker.

|System|Orders|Ontology|Criterion|Checks|
|---|---:|---:|---:|---:|
|Baseline|816|816|824|1,640|
|Pruning only|68|68|76|144|
|Reuse only|408|412|416|828|
|Both|34|38|42|80|

There are 748 orders omitted by pruning and 408 by reuse, with 374 in common. The retained set in the combined run equals I. The eight settlements agree after removing origin and publication. Each record has 89 events, yet differences in policies and derivations preclude a claim of identical records. The figures concern specific work units. They exclude the cost of publication, lookup, execution scheduling, final settlement and replay.

See the [experimental protocol](README.md) for the archived fixtures and their scope.
