# APC40 MK2 LED Mapper — compilación online

Este ZIP está preparado para compilar el programa automáticamente en Windows mediante GitHub Actions.

## No necesitas instalar Python ni ejecutar comandos.

### Pasos

1. Crea un repositorio nuevo en GitHub.
2. Sube TODO el contenido de este ZIP al repositorio.
3. En GitHub entra en:
   **Actions → Build APC40 MK2 LED Mapper → Run workflow**
4. Espera a que termine el proceso.
5. Entra en la ejecución terminada.
6. En **Artifacts** descarga:
   **APC40_MK2_LED_Mapper-Windows**
7. Dentro encontrarás:
   **APC40_MK2_LED_Mapper.exe**

GitHub realiza la compilación en un Windows virtual usando Python 3.12 y PyInstaller.

No tienes que instalar Python, PyInstaller ni escribir comandos en tu ordenador.

## Importante

El ejecutable controla la APC40 MK2 mediante MIDI de Windows. La APC40 MK2 debe estar conectada por USB.

Para dejar los colores encendidos continuamente, selecciona **Solid**.
