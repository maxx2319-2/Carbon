import pytest
import iupac


def mol(smiles):
    return iupac.create_graph(smiles)


def test_create_graph_removes_stereo():
    from rdkit import Chem
    assert Chem.MolToSmiles(mol("C/C=C/[C@H](O)C")) == "CC=CC(C)O"


@pytest.mark.parametrize("smiles, expected", [
    ("CCO", [("alkohol", 1)]),
    ("CC(=O)O", [("syre", 1)]),
    ("CC=O", [("aldehyd", 1)]),
    ("CC(C)=O", [("keton", 1)]),
    ("CCN", [("amin", 1)]),
    ("CC#N", [("nitril", 1)]),
    ("CC(N)=O", [("amid", 1)]),
    ("CC(=O)OC", [("ester", 1)]),
    ("CCCl", [("chlor", 1)]),
    ("CCBr", [("brom", 1)]),
    ("COC", [("ether", 0)]),
    ("OC(=O)CO", [("syre", 1), ("alkohol", 3)]),
    ("CCCC", []),
])
def test_sort_groups(smiles, expected):
    m = mol(smiles)
    assert iupac.sort_groups(m, iupac.find_groups(m)) == expected


@pytest.mark.parametrize("groups, expected", [
    ([("syre", 1), ("alkohol", 3)], "syre"),
    ([("alkohol", 1), ("amin", 2)], "alkohol"),
    ([("chlor", 1), ("keton", 2)], "keton"),
    ([("chlor", 1)], None),
    ([("ether", 0)], None),
    ([], None),
])
def test_find_principal(groups, expected):
    assert iupac.find_principal(groups) == expected


@pytest.mark.parametrize("smiles, expected", [
    ("C", []),
    ("CC", [0, 1]),
    ("CCCC(C)CO", [0, 4, 5]),
    ("CC(C)(C)C", [0, 2, 3, 4]),
    ("CCOCC", [0, 1, 3, 4]),
    ("O", []),
])
def test_find_leaves(smiles, expected):
    assert iupac.find_leaves(mol(smiles)) == expected


@pytest.mark.parametrize("smiles, expected", [
    ("C", {(0,)}),
    ("OC", {(1,)}),
    ("O", set()),
    ("CC", {(0, 1)}),
    ("CCCC(C)CO", {(0, 1, 2, 3, 4), (0, 1, 2, 3, 5), (4, 3, 5)}),
    ("CCOCC", {(0, 1), (3, 4)}),
    ("CCOC(=O)CC", {(0, 1), (3, 5, 6)}),
])
def test_find_chains(smiles, expected):
    m = mol(smiles)
    assert set(iupac.find_chains(m, iupac.find_leaves(m))) == expected


def main_chain(smiles):
    m = mol(smiles)
    groups = iupac.sort_groups(m, iupac.find_groups(m))
    return iupac.find_main_chain(m, groups, iupac.find_principal(groups))


@pytest.mark.parametrize("smiles, length, must_contain", [
    ("C", 1, {0}),
    ("CC", 2, {0, 1}),
    ("CCCCCC", 6, {0, 1, 2, 3, 4, 5}),
    ("CC(C)C", 3, {1}),
    ("CC(C)(C)C", 3, {1}),
    ("CCC(C)CC", 5, {2}),
    ("CCCC(CC)CO", 5, {0, 1, 2, 3, 6}),
    ("CCCC(C)CO", 5, {0, 1, 2, 3, 5}),
    ("C=CC(CCC)CC", 6, {0, 1, 2, 3, 4, 5}),
    ("C=C(CCC)CCCC", 8, {1, 2, 3, 4, 5, 6, 7, 8}),
    ("C#CC(CCC)CC", 6, {0, 1, 2, 3, 4, 5}),
    ("CCC(CC)C(C)C", 5, {2, 5}),
    ("CC(=O)O", 2, {0, 1}),
    ("OCC(C)(C)C", 3, {1, 2}),
])
def test_find_main_chain(smiles, length, must_contain):
    chain = main_chain(smiles)
    assert len(chain) == length
    assert must_contain <= set(chain)


def test_find_main_chain_without_carbon():
    assert main_chain("O") is None


@pytest.mark.parametrize("smiles, expected", [
    ("C", "methan"),
    ("CC", "ethan"),
    ("CCC", "propan"),
    ("CCCC", "butan"),
    ("CCCCC", "pentan"),
    ("CCCCCC", "hexan"),
    ("CCCCCCC", "heptan"),
    ("CCCCCCCC", "octan"),
    ("CCCCCCCCC", "nonan"),
    ("CCCCCCCCCC", "decan"),
    ("CCCCCCCCCCC", "undecan"),
    ("CCCCCCCCCCCC", "dodecan"),
    ("CCCCCCCCCCCCCCCCCCCC", "icosan"),
    ("CC(C)C", "2-methylpropan"),
    ("CC(C)CC", "2-methylbutan"),
    ("CCC(C)C", "2-methylbutan"),
    ("CC(C)(C)C", "2,2-dimethylpropan"),
    ("CC(C)CCC", "2-methylpentan"),
    ("CCCC(C)C", "2-methylpentan"),
    ("CCC(C)CC", "3-methylpentan"),
    ("CC(C)(C)CC", "2,2-dimethylbutan"),
    ("CC(C)C(C)C", "2,3-dimethylbutan"),
    ("CCC(CC)CC", "3-ethylpentan"),
    ("CC(C)C(C)CC", "2,3-dimethylpentan"),
    ("CC(C)CC(C)C", "2,4-dimethylpentan"),
    ("CCC(CC)C(C)C", "3-ethyl-2-methylpentan"),
    ("CC(C)(C)CC(C)C", "2,2,4-trimethylpentan"),
    ("CC(C)CC(CC)CC", "4-ethyl-2-methylhexan"),
    ("CCC(C)(CC)CC", "3-ethyl-3-methylpentan"),
    ("CCCC(CCC)CCCC", "4-propyloctan"),
    ("CCC(CC)CC(C)CC", "3-ethyl-5-methylheptan"),
    ("CCCC(C(C)C)CCC", "4-(propan-2-yl)heptan"),
    ("CCCCC(C(C)CC)CCCC", "5-(butan-2-yl)nonan"),
    ("CCCCC(C(C)(C)C)CCCC", "5-tert-butylnonan"),
    ("CCCCC(CC(C)C)CCCC", "5-(2-methylpropyl)nonan"),
    ("CCCCC(CC(C)(C)C)CCCC", "5-(2,2-dimethylpropyl)nonan"),
    ("CCCCC(CC(C)C)(CC(C)C)CCCC", "5,5-bis(2-methylpropyl)nonan"),
    ("CCCC(C(C)C)C(C(C)C)CCC", "4,5-di(propan-2-yl)octan"),
])
def test_name_alkanes(smiles, expected):
    assert iupac.name(smiles) == expected


@pytest.mark.parametrize("english, danish", [
    ("Acetic Acid", "eddikesyre"),
    ("Formic Acid", "myresyre"),
    ("Water", "vand"),
    ("Methane", "methan"),
    ("Isobutane", "isobutan"),
    ("Ethanol", "ethanol"),
    ("Acetone", "aceton"),
    ("Propanoic Acid", "propansyre"),
    ("Butanedioic acid", "butandisyre"),
    ("Ethyl Acetate", "ethylacetat"),
    ("Sodium Acetate", "natriumacetat"),
    ("Methylamine", "methylamin"),
    ("Chloroethane", "chlorethan"),
    ("But-2-ene", "but-2-en"),
])
def test_en_to_da(english, danish):
    assert iupac.en_to_da(english) == danish


@pytest.mark.parametrize("danish, english", [
    ("eddikesyre", "acetic acid"),
    ("propansyre", "propanoic acid"),
    ("methan", "methane"),
    ("chlorethan", "chloroethane"),
    pytest.param("ethylacetat", "ethyl acetate", marks=pytest.mark.xfail(reason="the alkyl split rule only matches esters ending in -oat, not -acetat", strict=True)),
    ("ethylethanoat", "ethyl ethanoate"),
    ("natriumacetat", "sodium acetate"),
])
def test_da_to_en(danish, english):
    assert iupac.da_to_en(danish) == english
