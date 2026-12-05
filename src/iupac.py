import re
from rdkit import Chem as ch
from itertools import combinations


STEMS = ["meth", "eth", "prop", "but", "pent", "hex", "hept", "oct", "non", "dec"]
UNITS = ["", "hen", "do", "tri", "tetra", "penta", "hexa", "hepta", "octa", "nona"]
TENS = ["", "deca", "icosa", "triaconta", "tetraconta", "pentaconta", "hexaconta", "heptaconta", "octaconta", "nonaconta"]
HUNDREDS = ["", "hecta", "dicta", "tricta", "tetracta", "pentacta", "hexacta", "heptacta", "octacta", "nonacta"]
THOUSANDS = ["", "kilia", "dilia", "trilia", "tetralia", "pentalia", "hexalia", "heptalia", "octalia", "nonalia"]

GROUPS = [
    ("syre", "[CX3](=O)[OX2H1]"),
    ("ester", "[CX3](=O)[OX2][#6]"),
    ("amid", "[CX3](=O)[NX3]"),
    ("nitril", "[CX2]#[NX1]"),
    ("aldehyd", "[CX3;H1,H2]=O"),
    ("keton", "[CX3](=O)([#6])[#6]"),
    ("alkohol", "[#6][OX2H]"),
    ("amin", "[#6][NX3;+0]"),
    ("nitro", "[#6][N+](=O)[O-]"),
    ("fluor", "[#6]F"),
    ("chlor", "[#6]Cl"),
    ("brom", "[#6]Br"),
    ("iod", "[#6]I"),
    ("ether", "[#6][OX2][#6]"),
]
SUFFIXES = ["syre", "ester", "amid", "nitril", "aldehyd", "keton", "alkohol", "amin"]

PREFIXES = {
    "syre": "carboxy",
    "amid": "carbamoyl",
    "nitril": "cyano",
    "aldehyd": "oxo",
    "keton": "oxo",
    "alkohol": "hydroxy",
    "amin": "amino",
    "nitro": "nitro",
    "fluor": "fluor",
    "chlor": "chlor",
    "brom": "brom",
    "iod": "iod",
}

MULTIPLIERS = ["", "", "di", "tri", "tetra", "penta", "hexa", "hepta", "octa", "nona", "deca"]
COMPLEX_MULTIPLIERS = ["", "", "bis", "tris", "tetrakis", "pentakis", "hexakis", "heptakis", "octakis", "nonakis", "decakis"]


def create_graph(smiles):
    result = ch.MolFromSmiles(smiles)
    if result is not None:
        ch.RemoveStereochemistry(result)
    return result


def find_groups(mol):
    found = []
    for name, poster in GROUPS:
        pattern = ch.MolFromSmarts(poster)
        for match in mol.GetSubstructMatches(pattern):
            found.append((name, match))
    return found

def sort_groups(mol,found):
    claimed = []
    cleaned = []
    for item, match in found:
        busy = False
        for seat in match:
            if mol.GetAtomWithIdx(seat).GetSymbol() != "C" and seat in claimed:
                busy = True
        if busy:
            continue
        for seat in match:
            if mol.GetAtomWithIdx(seat).GetSymbol() != "C":
                claimed.append(seat)
        cleaned.append((item, match[0]))
    return cleaned



def find_leaves(mol):
    leaves = []
    for atom in mol.GetAtoms():
        if atom.GetSymbol() != "C":
            continue
        carbons = 0
        for neighbor in atom.GetNeighbors():
            if neighbor.GetSymbol() == "C":
                carbons += 1
        if carbons == 1:
            leaves.append(atom.GetIdx())
    return leaves


def find_chains(mol,leaves):
    chains = []
    if leaves == []:
        for atom in mol.GetAtoms():
            if atom.GetSymbol() == "C":
                return [(atom.GetIdx(),)]

    for a, b in combinations(leaves,2):
        C_only = True
        path =    ch.GetShortestPath(mol,a,b)
        for atom in path:
            if mol.GetAtoms()[atom].GetSymbol() != "C":
                C_only = False
                break
        if C_only == True:
            chains.append(path)
    return chains

def find_principal(groups):
    for name in SUFFIXES:
        for item, carbon in groups:
            if item == name:
                return name
    return None

def score(mol,path,principal_carbons):
    groups = 0
    for c in principal_carbons:
        if c in path:
            groups += 1

    double = 0
    triple = 0
    for i in range(len(path)-1):
        bond = mol.GetBondBetweenAtoms(path[i], path[i + 1])
        if bond.GetBondType() == ch.BondType.DOUBLE:
            double += 1
        elif bond.GetBondType() == ch.BondType.TRIPLE:
            triple += 1

    subs = 0
    for idx in path:
        for neighbor in mol.GetAtomWithIdx(idx).GetNeighbors():
            if neighbor.GetIdx() not in path:
                subs += 1

    return (groups, len(path), double + triple, double, subs)



def find_main_chain(mol, groups, principal):
    chains = find_chains(mol, find_leaves(mol))
    if chains == []:
        return None
    principal_carbons = [carbon for item, carbon in groups if item == principal]
    return max(chains, key=lambda path: score(mol, path, principal_carbons))


def prefix_locants(mol, direction):
    locants = []
    for position, atom in enumerate(direction):
        for neighbor in mol.GetAtomWithIdx(atom).GetNeighbors():
            if neighbor.GetIdx() not in direction:
                locants.append(position + 1)
    return locants


def numerate_chain(mol,path):
    direction_A = path
    direction_B = path[::-1]

    locants = []

    locants.append(prefix_locants(mol,direction_A))
    locants.append(prefix_locants(mol,direction_B))

    direction = locants.index(min(locants))
    if direction == 0:
        return direction_A
    return direction_B

    
def stem(n):
    if n <= 10:
        return STEMS[n - 1]
    if n > 9999:
        return None
    units = UNITS[n % 10]
    if n % 100 == 11:
        units = "un"
    tens = TENS[n // 10 % 10]
    if tens == "icosa" and units != "" and units[-1] in "aeiou":
        tens = "cosa"
    word = units + tens + HUNDREDS[n // 100 % 10] + THOUSANDS[n // 1000]
    return word[:-1]

def chain_name(chain):
    s = stem(len(chain))
    if s is None:
        return None
    return s + "an"

def branch_atoms(mol,start,chain):
    seen = [start]
    todo = [start]
    while todo:
        atom = todo.pop()
        for neighbor in mol.GetAtomWithIdx(atom).GetNeighbors():
            i = neighbor.GetIdx()
            if i not in seen and i not in chain:
                seen.append(i)
                todo.append(i)
    return seen

def find_branches(mol,direction):
    branches = []
    for position, atom in enumerate(direction):
        for neighbor in mol.GetAtomWithIdx(atom).GetNeighbors():
            if neighbor.GetIdx() not in direction:
                branch = branch_atoms(mol, neighbor.GetIdx(), direction)
                branches.append((branch,position+1))

    return branches


def name_branches(mol,branches):
    named_branches = []
    for branch,locant in branches:
        C_only = True
        for atom in branch:
            if mol.GetAtomWithIdx(atom).GetSymbol() != "C":
                C_only = False
                break
        if C_only:
            named_branches.append((stem(len(branch)) + "yl",locant))
    grouped = {}
    for name, locant in named_branches:
        if name not in grouped:
            grouped[name] = []
        grouped[name].append(locant)

    return grouped
   
def name(smiles):
    mol = create_graph(smiles)
    if mol is None or mol.GetRingInfo().NumRings() > 0 or len(ch.GetMolFrags(mol)) > 1:
        return None
    for atom in mol.GetAtoms():
        if atom.GetSymbol() != "C":
            return None
    for bond in mol.GetBonds():
        if bond.GetBondType() != ch.BondType.SINGLE:
            return None
    groups = sort_groups(mol,find_groups(mol))
    principal = find_principal(groups)
    chain = find_main_chain(mol,groups,principal)
    if chain == None: return None

    chain = numerate_chain(mol, chain)
    branches = find_branches(mol,chain)
    chain = chain_name(chain)
    branches = name_branches(mol,branches)
    sorted_brances = []
    for branch_name in sorted(branches):
        locants = sorted(branches[branch_name])
        piece = ",".join(str(l) for l in locants) + "-" + MULTIPLIERS[len(locants)] + branch_name
        sorted_brances.append(piece)
    prefixes = "-".join(sorted_brances)

    return prefixes + chain


DA_EN_NAMES = {
    "eddikesyre": "acetic acid",
    "myresyre": "formic acid",
    "mælkesyre": "lactic acid",
    "citronsyre": "citric acid",
    "benzoesyre": "benzoic acid",
    "saltsyre": "hydrochloric acid",
    "svovlsyre": "sulfuric acid",
    "salpetersyre": "nitric acid",
    "flussyre": "hydrofluoric acid",
    "kulsyre": "carbonic acid",
    "vand": "water",
    "ammoniak": "ammonia",
    "druesukker": "glucose",
    "rørsukker": "sucrose",
}

DA_EN_METALS = {
    "natrium": "sodium",
    "kalium": "potassium",
    "jern": "iron",
    "kobber": "copper",
    "sølv": "silver",
    "guld": "gold",
    "bly": "lead",
    "kviksølv": "mercury",
    "zink": "zinc",
    "calcium": "calcium",
    "magnesium": "magnesium",
    "lithium": "lithium",
    "barium": "barium",
    "aluminium": "aluminium",
    "ammonium": "ammonium",
    "hydrogen": "hydrogen",
}

ALKYLS = "methyl|ethyl|propyl|butyl|pentyl|hexyl"

DA_EN_RULES = [
    (r"(an|en|yn)(di)?syre$", r"\1\2oic acid"),
    (r"syre$", "ic acid"),
    (r"(chlor|brom|fluor|iod)(?=[a-z])(?!o|id|at|it|ic)", r"\1o"),
    (rf"^({ALKYLS})(\w+oat)$", r"\1 \2"),
    (r"oat$", "oate"),
    (r"(?<!ac)(id|at|it)$", r"\1e"),
    (r"amin$", "amine"),
    (r"(an|-[\d,]+-(?:di|tri)?)on$", r"\1one"),
    (r"(an|en|yn)(-[\d,]+-)?(di|tri|tetra)", r"\1e\2\3"),
    (r"(?<!g)(an|en|yn)$", r"\1e"),
]

EN_DA_RULES = [
    (r"oic acid$", "syre"),
    (r"ic acid$", "syre"),
    (r"(chlor|brom|fluor|iod)o", r"\1"),
    (r"(an|en|yn)e(?=\b|di|tri|tetra)", r"\1"),
    (r"one\b", "on"),
    (r"amine\b", "amin"),
    (r"(id|at|it)e\b", r"\1"),
    (rf"^({ALKYLS}) (\w+at)$", r"\1\2"),
]


def da_to_en(name):
    name = name.strip().lower()
    if name in DA_EN_NAMES:
        return DA_EN_NAMES[name]
    m = re.match(rf"^({'|'.join(DA_EN_METALS)})(\(\w+\))?(.+)$", name)
    if m:
        name = f"{DA_EN_METALS[m[1]]}{m[2] or ''} {m[3]}"
    for pattern, repl in DA_EN_RULES:
        name = re.sub(pattern, repl, name)
    return name


def en_to_da(name):
    name = name.strip().lower().replace(";"," ")
    reverse = {en: da for da,en in DA_EN_NAMES.items()}
    if name in reverse:
        return reverse[name]
    for pattern,repl in EN_DA_RULES:
        name = re.sub(pattern,repl,name)
    
    metals = {en: da for da, en in DA_EN_METALS.items()}
    m = re.match(rf"^({'|'.join(metals)}) (.+)$", name)
    if m:
        name = metals[m[1]] + m[2]
    return name
