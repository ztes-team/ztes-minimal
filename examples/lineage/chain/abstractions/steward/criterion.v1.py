def tau(G, ant_last, ant_n, stw_n, w):
    # [τ] the authority in force: once per anticipation, the criterion and the ontology of result,
    #     both with the threshold the anticipation names
    s = w["specifications"]
    return (stw_n < ant_n and stw_n < G and w["h"] == ant_n and len(s) == 2
            and [x.get("abstraction") for x in s] == ["result", "result"]
            and [x.get("role") for x in s] == ["criterion", "ontology"]
            and all(x.get("constants", {}).get("T") == ant_last["next"] for x in s))
