import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import biotek
from features import TYPES

X_LINKED = {2, 3}
DOMINANT = {0, 2}
Y_LINKED = 4
MITO = 5
ROMAN = ["I", "II", "III", "IV", "V"]


def random_genes(sex, kind, q):
    allele = lambda: int(random.random() < q)
    if kind == Y_LINKED:
        return (allele(),) if sex == "M" else ()
    if kind == MITO:
        return (allele(),)
    if kind in X_LINKED and sex == "M":
        return (allele(),)
    return (allele(), allele())


def child_genes(sex, kind, father, mother):
    if kind == Y_LINKED:
        return father if sex == "M" else ()
    if kind == MITO:
        return mother
    if kind in X_LINKED:
        if sex == "M":
            return (random.choice(mother),)
        return (father[0], random.choice(mother))
    return (random.choice(father), random.choice(mother))


def status(genes, kind):
    count = sum(genes)
    if kind in (Y_LINKED, MITO) or kind in DOMINANT:
        return "sick" if count else "healthy"
    if count == len(genes):
        return "sick"
    return "carrier" if count else "healthy"


def make_people(kind):
    q = random.uniform(0.05, 0.3)
    generations = random.randint(2, len(ROMAN))
    max_people = random.randint(6, 40)
    marry_chance = random.uniform(0.4, 0.8)
    people = []

    def person(sex, gen, genes, father=None, mother=None):
        p = {"sex": sex, "gen": gen, "genes": genes, "father": father, "mother": mother}
        people.append(p)
        return p

    couples = [(person("M", 1, random_genes("M", kind, q)), person("F", 1, random_genes("F", kind, q)))]
    for gen in range(2, generations + 1):
        next_couples = []
        for father, mother in couples:
            for _ in range(random.randint(1, 5)):
                if len(people) >= max_people:
                    break
                sex = random.choice("MF")
                child = person(sex, gen, child_genes(sex, kind, father["genes"], mother["genes"]), father, mother)
                if gen < generations and random.random() < marry_chance:
                    spouse_sex = "F" if sex == "M" else "M"
                    spouse = person(spouse_sex, gen, random_genes(spouse_sex, kind, q))
                    next_couples.append((child, spouse) if sex == "M" else (spouse, child))
        couples = next_couples
    return people


def to_graph(people, kind, show_carriers):
    graph = biotek.graph()
    counts = {}
    for p in people:
        counts[p["gen"]] = counts.get(p["gen"], 0) + 1
        p["name"] = f"{ROMAN[p['gen'] - 1]}-{counts[p['gen']]}"
        graph.add_node(p["name"], counts[p["gen"]] * 75, 45 + (p["gen"] - 1) * 90, p["gen"], p["sex"])
        state = status(p["genes"], kind)
        graph.nodes[p["name"]].sick = state == "sick"
        graph.nodes[p["name"]].carrier = state == "carrier" and show_carriers
    couples = set()
    for p in people:
        if p["father"]:
            node = graph.nodes[p["name"]]
            node.father, node.mother = p["father"]["name"], p["mother"]["name"]
            couples.add((node.father, node.mother))
            graph.add_connection("child", node.father, p["name"])
            graph.add_connection("child", node.mother, p["name"])
    for father, mother in couples:
        graph.add_connection("partner", father, mother)
    return graph


def make_trees(n):
    trees = []
    for i in range(n):
        kind = i % len(TYPES)
        while True:
            graph = to_graph(make_people(kind), kind, random.random() < 0.5)
            if any(node.sick for node in graph.nodes.values()):
                break
        trees.append((graph, kind))
    random.shuffle(trees)
    return trees


if __name__ == "__main__":
    trees = make_trees(2000)
    print("Træer pr. type:", {TYPES[k]: sum(kind == k for _, kind in trees) for k in range(len(TYPES))})
    graph, kind = trees[0]
    print("Eksempel:", TYPES[kind])
    for node in graph.nodes.values():
        state = "syg" if node.sick else "bærer" if node.carrier else "rask"
        print(f"  {node.name:6} {node.type}  {state:6} forældre: {node.father} + {node.mother}")
        