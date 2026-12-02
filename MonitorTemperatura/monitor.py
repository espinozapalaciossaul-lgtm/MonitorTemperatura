"""Monitor local: inferencia TFLite y panel visual OpenCV."""

import argparse
import math
from pathlib import Path

import cv2
import numpy as np
import tensorflow as tf


MODEL_PATH = Path(__file__).with_name("modelo.tflite")


def create_interpreter():
    if not MODEL_PATH.is_file():
        raise FileNotFoundError("No existe modelo.tflite. Ejecuta primero entrenar.py.")
    interpreter = tf.lite.Interpreter(model_path=str(MODEL_PATH))
    interpreter.allocate_tensors()
    return interpreter


def predict(interpreter, temperature):
    input_info = interpreter.get_input_details()[0]
    output_info = interpreter.get_output_details()[0]
    # El modelo fue entrenado con temperaturas centradas en 25 °C.
    value = np.array([[temperature - 25.0]], dtype=input_info["dtype"])
    interpreter.set_tensor(input_info["index"], value)
    interpreter.invoke()
    return float(interpreter.get_tensor(output_info["index"])[0, 0])


def draw_panel(zone, temperature, score, basic=False, show_close_hint=True):
    width, height = 900, 520
    image = np.zeros((height, width, 3), dtype=np.uint8)
    image[:] = (43, 26, 22)
    cv2.circle(image, (780, 80), 180, (82, 48, 37), -1, cv2.LINE_AA)
    cv2.circle(image, (100, 495), 170, (75, 43, 33), -1, cv2.LINE_AA)
    overlay = image.copy()
    cv2.rectangle(overlay, (38, 35), (862, 485), (78, 64, 59), -1)
    image = cv2.addWeighted(overlay, 0.63, image, 0.37, 0)
    cv2.rectangle(image, (38, 35), (862, 485), (151, 127, 114), 1)
    alert = score >= 0.5
    color = (100, 115, 255) if alert else (159, 226, 109)
    cv2.putText(image, "THERMAL / MONITOR", (72, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (239, 233, 226), 2, cv2.LINE_AA)
    cv2.putText(image, "LECTURA SIMULADA  |  TENSORFLOW LITE", (72, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (194, 187, 176), 1, cv2.LINE_AA)
    cv2.putText(image, zone, (72, 204), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (225, 220, 212), 2, cv2.LINE_AA)
    cv2.putText(image, f"{temperature:.1f} C", (67, 315), cv2.FONT_HERSHEY_SIMPLEX, 2.5, (255, 255, 255), 4, cv2.LINE_AA)
    if not basic:
        cv2.putText(image, "ALERTA" if alert else "NORMAL", (72, 388), cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 2, cv2.LINE_AA)
        cv2.putText(image, f"Puntaje del modelo: {score:.4f}", (72, 430), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (220, 214, 205), 1, cv2.LINE_AA)
    if show_close_hint:
        cv2.putText(image, "Pulsa cualquier tecla para cerrar", (490, 458), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (197, 190, 180), 1, cv2.LINE_AA)
    return image


def main():
    parser = argparse.ArgumentParser(description="Clasifica una lectura simulada.")
    parser.add_argument("--zona", default="Almacenamiento")
    parser.add_argument("--temperatura", type=float)
    parser.add_argument("--sin-ventana", action="store_true", help="Muestra solo el resultado en consola.")
    parser.add_argument("--captura", type=Path, help="Guarda el panel generado como imagen PNG.")
    parser.add_argument("--basico", action="store_true", help="Dibuja el primer diseño sin estado ni puntaje.")
    args = parser.parse_args()
    temperature = args.temperatura
    if temperature is None:
        temperature = float(input("Temperatura en °C: ").replace(",", "."))
    if not math.isfinite(temperature):
        parser.error("La temperatura debe ser un numero finito.")
    if not args.zona.strip():
        parser.error("La zona no puede estar vacia.")
    score = predict(create_interpreter(), temperature)
    state = "ALERTA" if score >= 0.5 else "NORMAL"
    expected = "ALERTA" if temperature >= 25 else "NORMAL"
    print(f"Zona: {args.zona} | Temperatura: {temperature:.1f} °C | Puntaje: {score:.6f} | Modelo: {state} | Regla: {expected}")
    panel = draw_panel(args.zona, temperature, score, basic=args.basico)
    if args.captura and not cv2.imwrite(str(args.captura), panel):
        raise OSError(f"No se pudo guardar la captura: {args.captura}")
    if not args.sin_ventana:
        cv2.imshow("Monitor de temperatura", panel)
        cv2.waitKey(0)
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
