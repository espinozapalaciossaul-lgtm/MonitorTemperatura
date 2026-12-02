"""Entrena un clasificador binario y lo convierte a TensorFlow Lite."""

from pathlib import Path

import numpy as np
import tensorflow as tf


def main():
    np.random.seed(42)
    tf.random.set_seed(42)
    rng = np.random.default_rng(42)
    temperatures = rng.uniform(15.0, 35.0, 4000).astype(np.float32)
    labels = (temperatures >= 25.0).astype(np.float32)
    order = rng.permutation(len(temperatures))
    train, evaluation = order[:3200], order[3200:]

    # Centrar la entrada facilita aprender el umbral de 25 °C.
    inputs = (temperatures - 25.0).reshape(-1, 1)
    model = tf.keras.Sequential([
        tf.keras.layers.Input(shape=(1,)),
        tf.keras.layers.Dense(1, activation="sigmoid"),
    ])
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.05),
        loss="binary_crossentropy",
        metrics=["accuracy"],
    )
    model.fit(inputs[train], labels[train], epochs=30, batch_size=64, verbose=0)
    loss, accuracy = model.evaluate(inputs[evaluation], labels[evaluation], verbose=0)
    converted = tf.lite.TFLiteConverter.from_keras_model(model).convert()
    path = Path(__file__).with_name("modelo.tflite")
    path.write_bytes(converted)
    print(f"Evaluacion: precision={accuracy:.4f}, perdida={loss:.4f}")
    print(f"Modelo: {path.name}, {path.stat().st_size} bytes")


if __name__ == "__main__":
    main()
