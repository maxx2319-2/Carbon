import numpy as np
from features import TYPES, features
from path import resource_path


def predict(graph):
    data = np.load(resource_path("Assets/model.npz"))
    x = (np.array(features(graph)) - data["mean"]) / data["std"]
    weights = [data[f"w{i}"] for i in range(sum(name.startswith("w") for name in data.files))]
    for i in range(0, len(weights) - 2, 2):
        x = np.maximum(0, x @ weights[i] + weights[i + 1])
    z = (x @ weights[-2] + weights[-1]) / data["temperature"]
    p = np.exp(z - z.max())
    return dict(zip(TYPES, p / p.sum()))
