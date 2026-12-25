"""Makes App/Resources/platforms.tsv: which platform films and series were made for, from Wikidata (CC0: free for any use).
Run by .github/workflows/platforms.yml. One line each: platform, m/s/? (film, series, not known), TMDB number or empty, year or empty, name."""
import collections, json, sys, time, urllib.parse, urllib.request
OUT = sys.argv[1]
# Platform: its items, checked by hand on 2026-12-23, and the year of its first own films. "Distributed by" in Wikidata also
# means "was to be seen there for a while" (Titanic: Netflix, Disney+). It counts only for a title of that time or later that
# has no other distributor. (Crunchyroll makes next to nothing itself: there it is the anime only Crunchyroll has.)
ITEMS = {"Netflix": (["Q907311"], 2015), "Disney+": (["Q54958752"], 2019), "Prime Video": (["Q4740856"], 2015), "Apple TV": (["Q62446736"], 2019),
         "HBO Max": (["Q23633", "Q65359104"], 2020), "Paramount+": (["Q27903045"], 2020), "Hulu": (["Q1630304"], 2017), "Peacock": (["Q67765302"], 2020),
         "Crave": (["Q1325985", "Q18643693"], 2018), "Discovery+": (["Q103813557"], 2020), "Crunchyroll": (["Q1142035"], 1960), "Starz": (["Q2422698"], 9999),
         "Showtime": (["Q23589", "Q7503313"], 9999), "AMC+": (["Q105623640"], 2020), "Shudder": (["Q28137015"], 2016), "BritBox": (["Q30681965"], 2017)}
def ask(q):
    for n in range(6):
        try:
            r = urllib.request.Request("https://query.wikidata.org/sparql", data=urllib.parse.urlencode({"query": q, "format": "json"}).encode(),
                                       headers={"User-Agent": "SofalarkLists/1.0 (support@sofalark.com)", "Accept": "application/sparql-results+json"})
            with urllib.request.urlopen(r, timeout=90) as a: return json.load(a)["results"]["bindings"]
        except Exception as e:
            print("again:", type(e).__name__, str(e)[:120], flush=True); time.sleep(12 * (n + 1))
    raise SystemExit("Wikidata did not answer")
v = lambda b, k: b[k]["value"] if k in b else ""
lines, have = set(), collections.defaultdict(set)
for name, (items, since) in ITEMS.items():
    seen, tally = set(), collections.Counter()
    for prop in ("P449", "P750"):
        for q in items:
            for b in ask(f"""SELECT ?i ?movie ?tv (SAMPLE(?lab) AS ?label) (MIN(YEAR(?d)) AS ?y) (COUNT(DISTINCT ?other) AS ?others) WHERE {{ ?i wdt:{prop} wd:{q} .
              FILTER NOT EXISTS {{ ?i wdt:P4908 [] }} FILTER NOT EXISTS {{ ?i wdt:P31 ?t . VALUES ?t {{ wd:Q21191270 wd:Q3464665 wd:Q1983062 wd:Q21664088 wd:Q7889 }} }}
              OPTIONAL {{ ?i wdt:P4947 ?movie }} OPTIONAL {{ ?i wdt:P4983 ?tv }}
              OPTIONAL {{ ?i rdfs:label ?lab FILTER(LANG(?lab) IN ("en", "mul")) }} OPTIONAL {{ ?i wdt:P750 ?other }} OPTIONAL {{ ?i wdt:P577|wdt:P580 ?d }}
              }} GROUP BY ?i ?movie ?tv"""):
                i, y, label = v(b, "i"), v(b, "y"), " ".join(v(b, "label").split())
                if prop == "P750":
                    if (i, "P449") in seen: continue
                    if not y or int(y) < since or int(v(b, "others") or 0) != 1: tally["left out"] += 1; continue
                seen.add((i, prop))
                if not label and not v(b, "movie") and not v(b, "tv"): continue
                have[name].add(label.casefold())
                if v(b, "movie"): lines.add((name, "m", v(b, "movie"), y, label))
                if v(b, "tv"): lines.add((name, "s", v(b, "tv"), y, label))
                if not v(b, "movie") and not v(b, "tv") and y: lines.add((name, "?", "", y, label))
                tally[prop] += 1
            time.sleep(1)
    print("COUNT", name, dict(tally), "lines", sum(l[0] == name for l in lines), flush=True)
    if sum(tally[p] for p in ("P449", "P750")) < 5: raise SystemExit(f"{name}: next to nothing, the item must have changed")
# Known ones the strict rule leaves out (they were in cinemas too, or have a second distributor), put in by hand.
import os
for l in open(os.path.join(os.path.dirname(__file__), "platforms-extra.tsv"), encoding="utf-8"):
    l = tuple(l.rstrip("\n").split("\t"))
    if l[4].casefold() not in have[l[0]]: lines.add(l); have[l[0]].add(l[4].casefold())
order = list(ITEMS)
with open(OUT + "/platforms.tsv", "w", encoding="utf-8") as f:
    for l in sorted(lines, key=lambda l: (order.index(l[0]), l[1], int(l[2] or 0), l[4])): f.write("\t".join(l) + "\n")
KNOWN = {"Netflix": ["Stranger Things", "Bridgerton", "Squid Game", "Wednesday", "The Irishman", "Bird Box", "Extraction", "The Crown", "Ozark", "Glass Onion: A Knives Out Mystery", "Red Notice", "Our Planet", "Roma", "The Witcher", "Don't Look Up", "KPop Demon Hunters"],
         "Disney+": ["The Mandalorian", "Loki", "WandaVision", "Andor", "Ahsoka", "Soul", "Luca", "Hocus Pocus 2", "Moon Knight"], "Prime Video": ["The Boys", "Reacher", "Fallout", "Jack Ryan", "The Summer I Turned Pretty", "Road House", "The Tomorrow War"],
         "Apple TV": ["Ted Lasso", "Severance", "The Morning Show", "Slow Horses", "CODA", "Silo", "Pluribus"], "HBO Max": ["Game of Thrones", "The Last of Us", "Succession", "The White Lotus", "Euphoria", "The Sopranos", "Hacks"],
         "Hulu": ["The Handmaid's Tale", "Only Murders in the Building", "Prey", "Palm Springs"], "Paramount+": ["Star Trek: Discovery", "1883", "Tulsa King", "Halo"], "Peacock": ["Poker Face", "Bel-Air", "Twisted Metal"]}
for n, ts in KNOWN.items(): print("KNOWN", n, f"{sum(t.casefold() in have[n] for t in ts)}/{len(ts)}, missing:", [t for t in ts if t.casefold() not in have[n]])
NOT = {t.casefold() for t in ["Titanic", "The Matrix", "Frozen", "Inception", "Pulp Fiction", "Shrek", "Jaws", "The Godfather", "Forrest Gump", "Gladiator", "Mean Girls", "The Notebook", "Avatar", "The Dark Knight", "Toy Story", "Die Hard", "Back to the Future", "Friends",
       "Breaking Bad", "The Office", "Seinfeld", "Grey's Anatomy", "Suits", "The Walking Dead", "Peaky Blinders", "Barbie", "Oppenheimer", "Top Gun: Maverick", "Dune", "John Wick", "Get Out", "Joker"]}
for n in ITEMS: print("WRONG", n, [l for l in sorted(lines) if l[0] == n and l[4].casefold() in NOT])
import random; random.seed(2)
for n in ("Netflix", "Hulu", "Disney+", "Prime Video"): s = [l for l in sorted(lines) if l[0] == n and l[1] == "m"]; print("FILMS", n, len(s), [f"{l[4]} ({l[3]})" for l in random.sample(s, min(30, len(s)))])
