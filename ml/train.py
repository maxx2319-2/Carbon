import random
import sys
from pathlib import Path
import numpy as np
import tensorflow as tf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from simulate import make_trees
from features import TYPES, features

random.seed(0)
np.random.seed(0)
tf.random.set_seed(0)


def data(n):
    trees = make_trees(n)
    return np.array([features(g) for g, _ in trees], dtype="float32"), np.array([k for _, k in trees])


def softmax(z):
    e = np.exp(z - z.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)


def nll(p, labels):
    return -np.mean(np.log(p[np.arange(len(labels)), labels] + 1e-12))


def calibration(p, labels):
    confidence = p.max(1)
    right = p.argmax(1) == labels
    error = 0.0
    bins = np.linspace(0, 1, 11)
    for low, high in zip(bins, bins[1:]):
        mask = (confidence > low) & (confidence <= high)
        if mask.any():
            print(f"  {low:.0%}-{high:.0%}: says {confidence[mask].mean():.0%}, right {right[mask].mean():.0%} ({mask.sum()} trees)")
            error += mask.mean() * abs(confidence[mask].mean() - right[mask].mean())
    return error


X, y = data(100000)
X_test, y_test = data(2000)
mean, std = X.mean(0), X.std(0) + 1e-9

model = tf.keras.Sequential([
    tf.keras.layers.Input((X.shape[1],)),
    tf.keras.layers.Dense(64, activation="relu"),
    tf.keras.layers.Dense(64, activation="relu"),
    tf.keras.layers.Dense(64, activation="relu"),
    tf.keras.layers.Dense(len(TYPES), activation="softmax"),
])
model.compile("adam", "sparse_categorical_crossentropy", metrics=["accuracy", tf.keras.metrics.SparseTopKCategoricalAccuracy(2, name="top2")])
stop = tf.keras.callbacks.EarlyStopping(patience=20, restore_best_weights=True)
model.fit((X - mean) / std, y, epochs=1000, batch_size=64, validation_split=0.1, callbacks=[stop])
model.evaluate((X_test - mean) / std, y_test)

n_val = int(len(X) * 0.1)
val_logits = np.log(model.predict((X[-n_val:] - mean) / std, verbose=0) + 1e-12)
temperature = float(min(np.linspace(0.5, 5, 181), key=lambda t: nll(softmax(val_logits / t), y[-n_val:])))

test_logits = np.log(model.predict((X_test - mean) / std, verbose=0) + 1e-12)
p_test = softmax(test_logits / temperature)

print("\nConfusion matrix (rows = right answer, columns = guess):")
matrix = tf.math.confusion_matrix(y_test, p_test.argmax(1), num_classes=len(TYPES)).numpy()
print(" " * 22 + " ".join(f"{i:>5}" for i in range(len(TYPES))))
for i, (name, row) in enumerate(zip(TYPES, matrix)):
    print(f"  {i} {name:18}" + " ".join(f"{v:5}" for v in row))

print("\nCalibration before temperature scaling:")
before = calibration(softmax(test_logits), y_test)
print(f"\nCalibration after temperature scaling (temperature {temperature:.2f}):")
after = calibration(p_test, y_test)
print(f"\nCalibration error: {before:.3f} -> {after:.3f}")

weights = model.get_weights()
np.savez(ROOT / "Assets" / "model.npz", mean=mean, std=std, temperature=temperature, **{f"w{i}": w for i, w in enumerate(weights)})
