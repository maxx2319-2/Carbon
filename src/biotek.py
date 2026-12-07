import re

# nedavnings mønstre


class node:
    def __init__(self, name, type, carrier, gen, x, y):
        self.name = name
        self.type = type
        self.carrier = carrier
        self.x = x
        self.y = y
        self.gen = gen
        self.sick = False
        self.father = None
        self.mother = None


class connection:
    def __init__(self, type, start, end):
        self.type = type
        self.start = start
        self.end = end


class graph:
    def __init__(self):
        self.nodes = {}
        self.connections = []
        self.M_amount = 0
        self.F_amount = 0
        self.M_sick_amount = 0
        self.F_sick_amount = 0
        self.M_carrier_amount = 0
        self.F_carrier_amount = 0
        self.MF_sick_ratio = 0
        self.MF_carrier_ratio = 0
        self.gen_skip = False
        self.sickFatherWithSickSon = False
        self.sickFatherWithHealthDaugter = False
        self.sickSonWithHealthMother = False
        self.sickDaughterWithHealthyFather = False
        self.sickHealthyParentsWithSickChild = False
        self.sickMotherWithHealthyChild = False
        self.sickFatherWithSickChild = False
        self.sickFatherWithHealthySon = False
        self.gens = 0
        self.healthy_gens = 0
        self.people_count = 0

    def add_node(self, name, x, y, gen, type):
        self.nodes[name] = node(name, type, x=x, y=y, carrier=False, gen=gen)

    def add_connection(self, type, start, end):
        self.connections.append(connection(type, start, end))

    def M_sick_count(self):
        count = 0
        self.sickFatherWithSickSon = False
        self.sickSonWithHealthMother = False
        self.sickDaughterWithHealthyFather = False
        self.sickHealthyParentsWithSickChild = False
        for part in self.nodes.values():
            if part.type == "M" and part.sick:
                count +=1
                if part.father is not None and self.nodes[part.father].sick:
                    self.sickFatherWithSickSon = True
                if part.mother is not None and self.nodes[part.mother].sick == False:
                    self.sickSonWithHealthMother = True
                if part.mother is not None and part.father is not None and self.nodes[part.father].sick == False and self.nodes[part.mother].sick == False:
                    self.sickHealthyParentsWithSickChild = True
        self.M_sick_amount = count

    def F_sick_count(self):
        count = 0
        self.sickFatherWithHealthDaugter = False
        for part in self.nodes.values():
            if part.type == "F" and part.sick:
                count +=1
            if part.type == "F" and not part.sick and part.father is not None and self.nodes[part.father].sick:
                self.sickFatherWithHealthDaugter = True
            if part.type == "F" and part.sick and part.father is not None and self.nodes[part.father].sick == False:
                self.sickDaughterWithHealthyFather = True
            if part.sick and part.mother is not None and part.father is not None and self.nodes[part.father].sick == False and self.nodes[part.mother].sick == False:
                self.sickHealthyParentsWithSickChild = True
        self.F_sick_amount = count

    def find_MFSickRatio(self):
        if self.F_sick_amount != 0:
            self.MF_sick_ratio = self.M_sick_amount/self.F_sick_amount
        elif self.M_sick_amount == 0:
            self.MF_sick_ratio = 0
        else:
            self.MF_sick_ratio = float("inf")

    def M_carrier_count(self):
        count = 0
        for part in self.nodes.values():
            if part.type == "M" and part.carrier and not part.sick:
                count +=1
        self.M_carrier_amount = count

    def F_carrier_count(self):
        count = 0
        for part in self.nodes.values():
            if part.type == "F" and part.carrier and not part.sick:
                count +=1
        self.F_carrier_amount = count

    def find_MFCarrierRatio(self):
        if self.F_carrier_amount != 0:
            self.MF_carrier_ratio = self.M_carrier_amount/self.F_carrier_amount
        elif self.M_carrier_amount == 0:
            self.MF_carrier_ratio = 0
        else:
            self.MF_carrier_ratio = float("inf")

    def genskip(self):
        self.gen_skip = False
        self.gens = 0
        self.healthy_gens = 0
        gens = {}
        for part in self.nodes.values():
            if part.sick: gens[part.gen] = False
            elif part.gen not in gens: gens[part.gen] = True
        sick_gens = [gen for gen, healthy in gens.items() if not healthy]
        for gen, healthy in gens.items():
            if healthy and sick_gens and min(sick_gens) < gen < max(sick_gens):
                self.healthy_gens += 1
                self.gen_skip = True
            self.gens += 1


 

    def parent_rules(self):
        self.sickMotherWithHealthyChild = False
        self.sickFatherWithSickChild = False
        self.sickFatherWithHealthySon = False
        for part in self.nodes.values():
            if part.father is None or part.mother is None:
                continue
            father = self.nodes[part.father]
            mother = self.nodes[part.mother]
            if mother.sick and not part.sick:
                self.sickMotherWithHealthyChild = True
            if father.sick and part.sick:
                self.sickFatherWithSickChild = True
            if father.sick and part.type == "M" and not part.sick:
                self.sickFatherWithHealthySon = True

    def prepare_graph(self):
        self.M_sick_count()
        self.F_sick_count()
        self.M_carrier_count()
        self.F_carrier_count()
        self.find_MFSickRatio()
        self.find_MFCarrierRatio()
        self.genskip()
        self.parent_rules()
        self.people_count = len(self.nodes)
        
# DNA til peptid

DNA_CODON_TABLE = {
    "TTT": "Phe",
    "TTC": "Phe",
    "TTA": "Leu",
    "TTG": "Leu",
    "CTT": "Leu",
    "CTC": "Leu",
    "CTA": "Leu",
    "CTG": "Leu",
    "ATT": "Ile",
    "ATC": "Ile",
    "ATA": "Ile",
    "ATG": "Met",
    "GTT": "Val",
    "GTC": "Val",
    "GTA": "Val",
    "GTG": "Val",
    "TCT": "Ser",
    "TCC": "Ser",
    "TCA": "Ser",
    "TCG": "Ser",
    "CCT": "Pro",
    "CCC": "Pro",
    "CCA": "Pro",
    "CCG": "Pro",
    "ACT": "Thr",
    "ACC": "Thr",
    "ACA": "Thr",
    "ACG": "Thr",
    "GCT": "Ala",
    "GCC": "Ala",
    "GCA": "Ala",
    "GCG": "Ala",
    "TAT": "Tyr",
    "TAC": "Tyr",
    "TAA": "Stop",
    "TAG": "Stop",
    "CAT": "His",
    "CAC": "His",
    "CAA": "Gln",
    "CAG": "Gln",
    "AAT": "Asn",
    "AAC": "Asn",
    "AAA": "Lys",
    "AAG": "Lys",
    "GAT": "Asp",
    "GAC": "Asp",
    "GAA": "Glu",
    "GAG": "Glu",
    "TGT": "Cys",
    "TGC": "Cys",
    "TGA": "Stop",
    "TGG": "Trp",
    "CGT": "Arg",
    "CGC": "Arg",
    "CGA": "Arg",
    "CGG": "Arg",
    "AGT": "Ser",
    "AGC": "Ser",
    "AGA": "Arg",
    "AGG": "Arg",
    "GGT": "Gly",
    "GGC": "Gly",
    "GGA": "Gly",
    "GGG": "Gly",
}

RNA_CODON_TABLE = {
    "UUU": "Phe",
    "UUC": "Phe",
    "UUA": "Leu",
    "UUG": "Leu",
    "CUU": "Leu",
    "CUC": "Leu",
    "CUA": "Leu",
    "CUG": "Leu",
    "AUU": "Ile",
    "AUC": "Ile",
    "AUA": "Ile",
    "AUG": "Met",
    "GUU": "Val",
    "GUC": "Val",
    "GUA": "Val",
    "GUG": "Val",
    "UCU": "Ser",
    "UCC": "Ser",
    "UCA": "Ser",
    "UCG": "Ser",
    "CCU": "Pro",
    "CCC": "Pro",
    "CCA": "Pro",
    "CCG": "Pro",
    "ACU": "Thr",
    "ACC": "Thr",
    "ACA": "Thr",
    "ACG": "Thr",
    "GCU": "Ala",
    "GCC": "Ala",
    "GCA": "Ala",
    "GCG": "Ala",
    "UAU": "Tyr",
    "UAC": "Tyr",
    "UAA": "Stop",
    "UAG": "Stop",
    "CAU": "His",
    "CAC": "His",
    "CAA": "Gln",
    "CAG": "Gln",
    "AAU": "Asn",
    "AAC": "Asn",
    "AAA": "Lys",
    "AAG": "Lys",
    "GAU": "Asp",
    "GAC": "Asp",
    "GAA": "Glu",
    "GAG": "Glu",
    "UGU": "Cys",
    "UGC": "Cys",
    "UGA": "Stop",
    "UGG": "Trp",
    "CGU": "Arg",
    "CGC": "Arg",
    "CGA": "Arg",
    "CGG": "Arg",
    "AGU": "Ser",
    "AGC": "Ser",
    "AGA": "Arg",
    "AGG": "Arg",
    "GGU": "Gly",
    "GGC": "Gly",
    "GGA": "Gly",
    "GGG": "Gly",
}


def DNA_to_peptide(dna_seq):
    split = dna_seq.split()
    for part in split:
        if len(part) % 3 == 0:
            continue
        else:
            return "Error: kodon længder er ikke rigtige"

    if len(dna_seq.replace(" ", "")) % 3 == 0:
        codons = re.findall("...", (dna_seq.upper()).replace(" ", ""))

        invalid = [c for c in codons if c not in DNA_CODON_TABLE]
        if invalid:
            return f"Error: ukendt kodon {', '.join(invalid)}"

        return ", ".join(DNA_CODON_TABLE[codon] for codon in codons)
    else:
        return "Error: Antal baser skal gå op i 3"


def RNA_to_peptide(rna_seq):
    split = rna_seq.split()
    for part in split:
        if len(part) % 3 == 0:
            continue
        else:
            return "Error: kodon længder er ikke rigtige"

    if len(rna_seq.replace(" ", "")) % 3 == 0:
        codons = re.findall("...", (rna_seq.upper()).replace(" ", ""))

        invalid = [c for c in codons if c not in RNA_CODON_TABLE]
        if invalid:
            return f"Error: ukendt kodon {', '.join(invalid)}"

        return ", ".join(RNA_CODON_TABLE[codon] for codon in codons)

    else:
        return "Error: Antal baser skal gå op i 3"


def mutation_analyse(rask, muteret):
    if rask == muteret:
        return ["Ingen mutation, begge strenge er det samme"]

    start = 0
    while start < min(len(rask), len(muteret)) and rask[start] == muteret[start]:
        start += 1
    end = len(rask)
    end_mut = len(muteret)
    while end > start and end_mut > start and rask[end - 1] == muteret[end_mut -1]:
        end -= 1
        end_mut -= 1

    diff = len(muteret) - len(rask)
    if diff != 0:
        n = abs(diff)
        kind = "Insertion" if diff > 0 else "Deletion"
        bases = "base" if n == 1 else "baser"
        shift = "In frame mutation" if n % 3 == 0 else "Frameshift mutation"
        return [f"{kind} af {n} {bases} ved base nr {start + 1}. {shift}"]

    if len(rask) % 3 != 0:
        raise ValueError("Kodon længderne går ikke op i 3")

    to_peptide = RNA_to_peptide if "U" in rask + muteret else DNA_to_peptide
    peptide_sick = [p.strip() for p in to_peptide(muteret).split(",")]
    peptide_healthy = [p.strip() for p in to_peptide(rask).split(",")]

    output = []
    for i in range(start, end):
        if rask[i] == muteret[i]:
            continue
        amino_sick = peptide_sick[i // 3]
        amino_healthy = peptide_healthy[i // 3]
        if amino_healthy == amino_sick:
            output.append(f"Tavs mutation ved base nr {i + 1}")
        elif amino_sick == "Stop":
            output.append(f"Nonsensmutation ved base nr {i + 1}")
        else:
            output.append(f"Missensmutation ved base nr {i + 1}")

    return output