import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from sklearn.metrics import ConfusionMatrixDisplay, classification_report
from sklearn.model_selection import train_test_split

data = Path(sys.argv[1])
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
tf.keras.utils.set_random_seed(42)

classes = sorted(p.name for p in data.iterdir() if p.is_dir())
files, labels = [], []
for i, name in enumerate(classes):
    for f in sorted((data / name).iterdir()):
        if f.suffix.lower() in (".jpg", ".jpeg", ".png"):
            files.append(str(f))
            labels.append(i)

train_x, rest_x, train_y, rest_y = train_test_split(files, labels, test_size=0.3, stratify=labels, random_state=42)
val_x, test_x, val_y, test_y = train_test_split(rest_x, rest_y, test_size=0.5, stratify=rest_y, random_state=42)


def load(path, label):
    image = tf.io.decode_image(tf.io.read_file(path), channels=3, expand_animations=False)
    return tf.image.resize(image, (224, 224)), label


augment = tf.keras.Sequential([
    tf.keras.layers.RandomFlip("horizontal_and_vertical"),
    tf.keras.layers.RandomRotation(0.15),
    tf.keras.layers.RandomZoom(0.15),
])


def make(x, y, training=False):
    ds = tf.data.Dataset.from_tensor_slices((x, y))
    if training:
        ds = ds.shuffle(len(x))
    ds = ds.map(load, num_parallel_calls=tf.data.AUTOTUNE).batch(64)
    if training:
        ds = ds.map(lambda a, b: (augment(a, training=True), b), num_parallel_calls=tf.data.AUTOTUNE)
    return ds.prefetch(tf.data.AUTOTUNE)


train_ds = make(train_x, train_y, True)
val_ds = make(val_x, val_y)
test_ds = make(test_x, test_y)

inputs = tf.keras.Input((224, 224, 3))
scaled = tf.keras.layers.Rescaling(1 / 127.5, offset=-1)(inputs)
base = tf.keras.applications.MobileNetV2(input_tensor=scaled, include_top=False, weights="imagenet")
base.trainable = False
x = tf.keras.layers.GlobalAveragePooling2D()(base.output)
x = tf.keras.layers.Dropout(0.3)(x)
outputs = tf.keras.layers.Dense(len(classes), activation="softmax")(x)
model = tf.keras.Model(base.inputs, outputs)


def fit(rate, epochs):
    model.compile(tf.keras.optimizers.Adam(rate), "sparse_categorical_crossentropy", metrics=["accuracy"])
    model.fit(train_ds, validation_data=val_ds, epochs=epochs, callbacks=[
        tf.keras.callbacks.EarlyStopping(patience=2, restore_best_weights=True),
    ])
    model.save(out / "model.keras")


fit(1e-3, 5)
base.trainable = True
for layer in base.layers[:-30]:
    layer.trainable = False
for layer in base.layers:
    if isinstance(layer, tf.keras.layers.BatchNormalization):
        layer.trainable = False
fit(1e-5, 5)

(out / "classes.json").write_text(json.dumps(classes))
pred = model.predict(test_ds).argmax(axis=1)
report = classification_report(test_y, pred, target_names=classes, digits=4)
print(report)
print("TensorFlow", tf.__version__)
(out / "report.txt").write_text(report)
fig, ax = plt.subplots(figsize=(20, 20))
ConfusionMatrixDisplay.from_predictions(test_y, pred, display_labels=classes, xticks_rotation=90, ax=ax, colorbar=False)
fig.tight_layout()
fig.savefig(out / "confusion_matrix.png", dpi=120)
