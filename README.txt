# APC40 MK2 LED Mapper

Programa gratuito para Windows para configurar los LEDs RGB de una Akai APC40 MK2.

## Qué hace

- Detecta las salidas MIDI de Windows sin instalar librerías MIDI.
- Selecciona la salida de la APC40 MK2.
- Muestra los 40 Clip Launch + 5 Scene Launch RGB (45 controles).
- Permite elegir los colores de la paleta real de la APC40 MK2.
- Permite elegir Solid, One-shot, Pulse y Blink.
- Guarda/carga configuraciones `.apc40.json`.
- Envía inmediatamente el estado a la APC40 MK2.
- No necesita Bome, ShowCockpit ni OsiMIDI.

La base del protocolo es el archivo `AkaiAPC40Utils.java` proporcionado por el usuario y el protocolo oficial de Akai.

## Importante para tu caso

Para que el color quede encendido permanentemente, deja el modo en **Solid**.

El programa usa el canal MIDI 0 para Solid y los códigos de color del protocolo de la APC40 MK2.

## Ejecutar sin compilar

En Windows 10/11 con Python 3 instalado:

    python APC40_MK2_LED_Mapper.py

No requiere `mido`, `rtmidi` ni otros paquetes.

## Crear un EXE

1. Instala Python 3 en Windows y marca "Add Python to PATH".
2. Abre `build_windows.bat`.
3. El script instala PyInstaller si hace falta y crea:

    dist\APC40_MK2_LED_Mapper.exe

El EXE resultante es independiente de Python.

## Uso

1. Conecta la APC40 MK2 por USB.
2. Abre el programa.
3. En MIDI OUT selecciona `APC40 MKII` (o el nombre que Windows le asigne).
4. Pulsa Conectar.
5. Selecciona un pad.
6. Elige un color de la paleta o usa "Elegir color…".
7. Deja `Solid`.
8. Pulsa `APLICAR AL PAD`.
9. Usa Guardar configuración para conservar el mapa.

## Siguiente ampliación

La arquitectura deja preparado el envío de colores por MIDI para añadir después un modo ONYX:
ONYX OSC -> puente -> APC40 MK2.
