# Monitor de temperatura

Proyecto académico con lecturas simuladas. El tablero web registra temperaturas
por zona y muestra un panel generado con Python, TensorFlow Lite y OpenCV.
La regla del tablero considera **ALERTA desde 25,0 °C**; la predicción del
modelo puede diferir cerca de ese umbral.

## Compartir o descargar el proyecto

Comparte la carpeta `MonitorTemperatura` en un archivo ZIP o descarga y
descomprime el proyecto desde el lugar donde se haya publicado. No hay un
enlace de descarga configurado en este proyecto.

No incluyas la carpeta `.venv`: cada persona debe crear su propio entorno.
Verifica que la carpeta descomprimida incluya `requirements.txt`,
`servidor.py`, `monitor.py`, `modelo.tflite`, `index.html`, `app.js` y
`style.css`. El modelo ya está incluido, por lo que no es necesario entrenarlo
para iniciar la aplicación.

## Requisitos para Windows

- Python 3.11 de 64 bits, disponible en [python.org](https://www.python.org/downloads/).
  Durante la instalación, habilita la opción de agregar Python al PATH.
- Conexión a internet para instalar las dependencias.
- Un navegador como Chrome o Edge.

Estas instrucciones están pensadas para Windows y PowerShell. El proyecto no
se ha comprobado en todas las computadoras ni en otros sistemas operativos.

## Instalación inicial

Abre la carpeta `MonitorTemperatura` en VS Code y abre una terminal PowerShell
**dentro de esa carpeta**. Ejecuta los comandos siguientes, uno por uno:

```powershell
py -3.11 --version
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "import cv2, numpy, pandas, tensorflow; print('Entorno listo')"
```

La instalación puede tardar varios minutos. Los comandos usan directamente el
Python del entorno, sin necesidad de activar `.venv`. Si `py` no se reconoce,
comprueba la instalación de Python y del Python Launcher para Windows.

Las dependencias no tienen versiones fijadas; cambios futuros en los paquetes
pueden requerir ajustes. En VS Code, para ejecutar los archivos Python con el
botón del editor, usa **Python: Select Interpreter** y selecciona
`MonitorTemperatura\.venv\Scripts\python.exe`.

## Iniciar el tablero

Desde una terminal abierta dentro de `MonitorTemperatura`, ejecuta:

```powershell
.\.venv\Scripts\python.exe servidor.py
```

Cuando aparezca el mensaje del servidor, abre
**http://127.0.0.1:8765/** en el navegador de esa misma computadora. Mantén
la terminal abierta mientras uses el tablero; para detener el servidor, pulsa
`Ctrl+C` en ella. En las siguientes ocasiones solo necesitas iniciar el
servidor, sin repetir la instalación.

Selecciona una zona, escribe una temperatura y pulsa **Registrar lectura**.
La página mostrará la imagen generada por Python y los resultados del modelo
y de la regla por separado. Abrir `index.html` directamente permite registrar
lecturas, pero no genera el panel de Python.

El historial se guarda en el navegador y depende de la dirección utilizada.
No se transfiere automáticamente a otra computadora ni desde `file://` a
`http://127.0.0.1:8765/`. Puedes exportar a CSV las filas visibles con los
filtros activos; el tablero no incluye una función de importación.

## Problemas frecuentes

- **`No module named 'cv2'` u otra dependencia:** ejecuta el servidor con
  `.\.venv\Scripts\python.exe` y comprueba que la instalación terminó sin
  errores. Si ejecutas desde VS Code, revisa también el intérprete seleccionado.
- **El navegador no abre la página:** comprueba que el servidor esté
  ejecutándose y usa `http://127.0.0.1:8765/` en la misma computadora.
- **El puerto 8765 está ocupado:** cierra el programa que lo utiliza solo si
  sabes cuál es y puedes cerrarlo; después vuelve a iniciar el servidor.
- **Aparece una advertencia de TensorFlow Lite:** la versión instalada puede
  mostrar una advertencia de deprecación. Si ocurre un error y el servidor no
  inicia, revisa el mensaje en la terminal y la versión de las dependencias.
- **La lectura de 25,0 °C muestra estados diferentes:** la regla indica
  ALERTA, pero el modelo incluido puede predecir NORMAL cerca del umbral.

## Opciones adicionales

Para ejecutar el panel OpenCV como ventana independiente:

```powershell
.\.venv\Scripts\python.exe monitor.py --zona Almacenamiento --temperatura 24.9
```

La ventana se cierra con cualquier tecla. Si omites `--temperatura`, el
programa la solicita por consola. Para comprobar cinco casos sin ventana:

```powershell
23.0, 24.9, 25.0, 25.1, 25.3 | ForEach-Object { .\.venv\Scripts\python.exe monitor.py --temperatura $_ --sin-ventana }
```

Para volver a entrenar el modelo, ejecuta:

```powershell
.\.venv\Scripts\python.exe entrenar.py
```

Esto reemplaza `modelo.tflite` y puede cambiar las predicciones.

Las lecturas no proceden de sensores reales y este proyecto no sustituye un
dispositivo de seguridad.
