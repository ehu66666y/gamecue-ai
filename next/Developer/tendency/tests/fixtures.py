"""Synthetic studio scene with a cracked wind gauge. No existing story beats."""
from itertools import permutations


def fixtures():
    ids = ["a_cover", "h_listen", "z_tilt"]
    a,b,c = ids
    terms = (2100,450,250)

    def result(why, candidate="", score=0, ttl=0):
        return "|".join(map(str, (why, candidate, score, ttl)))

    def review(candidate=c, score=770, ttl=1650):
        return result("review",candidate,score,ttl)

    def encode(names, scores, priority, played, time, expected):
        def pairs(mapping):
            return ",".join(f"{k}:{v}" for k,v in mapping.items())
        return "\t".join([",".join(names),pairs(scores),pairs(priority),
                           ",".join(played),*map(str,time)]),expected

    # Sorting candidates by ID would pick a_cover in each of the first three ties.
    # All six catalog orders and both orders in each map must agree by identity.
    all_equal = dict.fromkeys(ids,770)
    allowed = dict.fromkeys(ids,20)
    panels = [
        (all_equal, {a:20,b:20,c:30}, [], review()),
        (all_equal, allowed, [c,a,"none",b,a], review()),
        (all_equal, allowed, [], result("tie")),
        (all_equal, allowed, [b], result("tie")),
        ({a:203,b:900,c:770}, {a:1000,b:0,c:1}, [], review()),
        ({b:900}, {c:900}, [], result("blocked")),
        ({a:0,c:0}, allowed, [], result("no_candidate")),
        ({}, allowed, [c], result("no_candidate")),
        ({a:770,c:770,b:902},allowed,[b]*64,review(b,902)),
        ({a:770,b:770,c:770},allowed,[a,c,"none"],review(b)),
    ]
    for prefs,permissions,history,answer in panels:
        for names in permutations(ids):
            for scores in (prefs,dict(reversed(list(prefs.items())))):
                for host in (permissions,dict(reversed(list(permissions.items())))):
                    yield encode(names,scores,host,history,terms,answer)

    for time,answer in [
        ((500,250,250),review(ttl=250)),
        ((499,250,250),result("budget")),
        ((80,250,250),result("budget")),
        ((29001,1,200),review(ttl=15000)),
        ((1,0,1),review(ttl=1)),
        ((-1,2,1),result("invalid")),
        ((1200,-1,1),result("invalid")),
        ((1200,20,0),result("invalid")),
        ((1200,20,15001),result("invalid")),
    ]:
        yield encode(ids,{c:770},allowed,[],time,answer)

    for names,scores,host,played in [
        ([],{},{},[]), (ids+[c],{c:770},allowed,[]), (["none"],{},{},[]),
        (["still"],{},{},[]), (["x"*33],{},{},[]),
        (["slow bow"],{},{},[]), (["鞠躬"],{},{},[]), (list("abcdefghi"),{},{},[]),
        (ids,{a:1001},allowed,[]), (ids,{b:-1},allowed,[]),
        (ids,{c:770},{"gone":700},[]), (ids,{"gone":900},allowed,[]),
        (ids,{c:770},{a:0,c:1001},[]), (ids,all_equal,allowed,["lost"]),
        (ids,all_equal,allowed,[b]*65),
    ]:
        yield encode(names,scores,host,played,terms,result("invalid"))

    # The catalog permits case-sensitive IDs. An English locale cannot fold them.
    yield encode(["Turn","turn"], {"Turn":13,"turn":33}, {"Turn":99,"turn":1},
                 [], terms,review("turn",33))
