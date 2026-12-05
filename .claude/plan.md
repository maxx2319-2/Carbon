0. Setup
Install RDKit in .venv (pip install rdkit) and add it to requirements.txt.
PyInstaller usually doesn't find all of RDKit by itself. In build.spec you'll probably need collect_all('rdkit') for hidden imports and data files.
Input: the bridge already gives you SMILES from Ketcher (setSmiles). In Python, Chem.MolFromSmiles(smiles) turns it into a graph you can walk: mol.GetAtoms(), atom.GetNeighbors(), bond.GetBondType(), atom.GetTotalNumHs().
Stereo comes later, so for now call Chem.RemoveStereochemistry(mol). Then the name never claims something it doesn't know.
1. Find functional groups with SMARTS
Don't write graph code to recognize groups. Use SMARTS patterns: Chem.MolFromSmarts(...) plus mol.GetSubstructMatches(...). Make one pattern per group:

Group	Danish ending	As prefix
carboxylic acid	-syre	carboxy-
ester	-oat	–
amide	-amid	carbamoyl-
nitrile	-nitril	cyano-
aldehyde	-al	oxo- / formyl-
ketone	-on	oxo-
alcohol	-ol	hydroxy-
amine	-amin	amino-
halogen	–	fluor-, chlor-, brom-, iod-
ether	–	methoxy-, ethoxy- …
The order of the table is the seniority order. The highest group present in the molecule becomes the ending, and everything else becomes prefixes. Halogens and ethers are always prefixes. For each match, store which carbon carries the group. You'll need that for the locants.

2. Choose the main chain (the heart of the whole thing)
The trick is to make every candidate a tuple of criteria and simply take max(). The IUPAC 2013 order:

Most principal groups (the ones that become the ending)
Ring beats chain (a 2013 rule; it comes in at stage 4)
Longest chain (this is the 2013 change)
Most multiple bonds
Most double bonds
Most substituents
How to find the candidates: without rings, the carbon skeleton is a tree. In a tree there is exactly one path between two leaves (carbons with only one carbon neighbor). So you take all pairs of leaves, get the path with Chem.GetShortestPath(mol, a, b), and that's a candidate. If the principal group is an end group (acid, aldehyde, nitrile, amide), the chain must end at its carbon. Throw away candidates that don't contain all the principal groups' carbons.

3. Number the chain
The chain can be numbered in 2 directions. For each direction, compute locant lists and compare them in this order:

Locants of the ending (principal groups)
Locants of all multiple bonds together (en + yn)
Locants of double bonds
Locants of all prefixes together
Lowest locant to the prefix that comes first alphabetically
The IUPAC "first point of difference" rule is exactly how Python compares sorted lists ([2,3,5] < [2,4,4]). So again you just build a tuple of lists and take min(). You'll reuse this same trick for rings later.

4. Name the substituents (recursion)
Everything attached to the chain without being part of it is a branch. A branch is just a small molecule, so you name it with the same functions as in steps 2–3, with two differences:

The attachment atom must be in the chain and gets locant 1 (or the lowest possible).
The ending is "-yl": propyl, propan-2-yl, 2-methylpropyl.
IUPAC 2013 prefers propan-2-yl over isopropyl and butan-2-yl over sec-butyl, but keeps tert-butyl. Decide whether you want the 2013 form or the textbook names here. That's a small lookup table at the end.

Branched substituents go in parentheses: 3-(2-methylpropyl)hexan.

5. Put the name together
The pieces in order: [prefixes sorted alphabetically][stem][an/en/yn][ending]

Stems: meth, eth, prop, but, pent, hex, hept, oct, non, dec. Above 10 you build them from parts (undec, dodec, tridec … icos). Make a function, not a list.
Multipliers: di, tri, tetra, penta … for simple substituents; bis, tris for parenthesized ones.
Alphabetical order: ignore di/tri when sorting (dimethyl sorts under "m"). Inside parentheses the full name counts: (1,2-dimethylpropyl) sorts under "d".
Formatting: comma between numbers, hyphen between number and letter: 2,2-dimethylpropan, propan-2-ol, buta-1,3-dien (the "a" gets added when a multiplier follows).
Danish is easier than English: stems never end in "e" (ethan, not ethane), so you never need English vowel elision. Acids: ethansyre, butandisyre. Esters are written as one word: ethylethanoat.
Leaving out locants: leave them out when the position is forced: end-group endings (propansyre, not propan-1-syre), chains of 1–2 carbons (ethanol, chlorethan), and monosubstituted rings (chlorbenzen). Otherwise always include them (propan-1-ol).
6. Rings (stage 4)
mol.GetRingInfo().AtomRings() gives you the rings. A simple carbon ring becomes cyclo + stem (cyclohexan, cyclohexen). An aromatic 6-ring becomes benzen.
Numbering: try every ring atom as 1, in both directions, and use the same min() over locant tuples as in step 3.
Ring vs chain: first the principal groups decide (OH on a chain → the chain is the parent: cyclohexylmethanol), then the ring wins (propylbenzen).
Rings as substituents: phenyl, cyclohexyl.
Retained names: keep a table of ring systems with fixed names and fixed numbering (phenol, benzoesyre, benzaldehyd, anilin, naphthalen, pyridin, furan, thiophen, pyrrol, indol …). Store each one as a template molecule with atom numbers, and use GetSubstructMatch to map your molecule onto the template's numbering.
Give up when needed: if an atom is in more than two rings, or the ring system is bridged/spiro and not in your table → return None → fall back to PubChem.
7. Special cases (stage 6)
Ester: split at the O. The acid part is named as an acid with the ending -oat, and the alcohol part as an alkyl group, written together → methylpropanoat.
Ether: the senior side becomes the parent, the other side becomes alkoxy → methoxyethan.
N-substituents on amines and amides: N-methylethanamin.
Salts: the metal ion goes first → natriumethanoat.
8. Stereo (later)
When the rest works: rdCIPLabeler.AssignCIPLabels(mol) gives you R/S on atoms and E/Z on double bonds. Then you only have to put them in front with locants: (2E)-but-2-en, (2R)-butan-2-ol. RDKit does the hard part (the CIP rules), and that's exactly why you wanted RDKit.

9. Testing (do this from the start)
tests/test_namer.py with a parametrized table of SMILES → Danish name. Add 20–30 molecules per stage before you build the stage (CLAUDE.md, section 5).
For more test data: fetch IUPACName from PubChem for a few hundred molecules and translate English → Danish with simple string rules (-ane→-an, -oic acid→-syre, chloro→chlor, -oate→-oat …). Careful: PubChem's names aren't always 2013 preferred names, so treat differences as "check by hand", not as automatic failures.
Start with steps 2+3+5 for plain alkanes. That's the engine everything else plugs into, so if you get the sort-tuple approach right there, the other stages mostly just add more criteria to the same tuples.

D-don't get lost. If you get stuck on a stage, ask me and I'll go through it with you. Not because I care or anything.

I am not tweaking hmph