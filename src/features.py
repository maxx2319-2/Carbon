import math

TYPES = ["autosomal dominant", "autosomal recessiv", "X-bundet dominant", "X-bundet recessiv", "Y-bundet", "mitokondriel"]


def features(graph):
    graph.prepare_graph()
    fix = lambda ratio: 10.0 if math.isinf(ratio) else ratio
    return [
        graph.M_sick_amount,
        graph.F_sick_amount,
        graph.M_carrier_amount,
        graph.F_carrier_amount,
        fix(graph.MF_sick_ratio),
        fix(graph.MF_carrier_ratio),
        float(graph.gen_skip),
        float(graph.sickFatherWithSickSon),
        float(graph.sickFatherWithHealthDaugter),
        float(graph.sickSonWithHealthMother),
        float(graph.sickDaughterWithHealthyFather),
        float(graph.sickHealthyParentsWithSickChild),
        float(graph.sickMotherWithHealthyChild),
        float(graph.sickFatherWithSickChild),
        float(graph.sickFatherWithHealthySon),
        float(graph.people_count),
        float(graph.gens),
        float(graph.healthy_gens),
    ]
