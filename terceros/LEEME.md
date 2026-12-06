# Bibliotecas de terceros que van en el repositorio

Dos binarios que no se pueden instalar con pip tal cual y que `compilar.bat` copia a la versión compilada. Las huellas
SHA-256 sirven para comprobar que el archivo es el que se puso aquí: en PowerShell, `Get-FileHash <archivo>`.

## openal_soft/soft_oal.dll

- Qué es: OpenAL Soft 1.25.2, la biblioteca del sonido envolvente (`juego/audio_al.py`), compilada para Windows de 64 bits.
- De dónde sale: la versión para Windows de 64 bits publicada por el proyecto OpenAL Soft, https://openal-soft.org/.
- Licencia: GNU LGPL 2, en `openal_soft/LICENCIA_OpenAL_Soft.txt`. Se usa como biblioteca dinámica, sin cambios: se puede sustituir por otra versión.
- SHA-256: `3963b06e319180700be0bcc0d027336664bb3a4975876b4a5442f10746fab5b4`
- Tamaño: 3834368 bytes.

## numpy_antiguo/numpy-2.5.4-cp315-cp315-win_amd64.whl

- Qué es: numpy 2.5.4 para Python 3.15, compilado sin instrucciones mínimas del procesador (`cpu-baseline=none`), para que el juego funcione en equipos antiguos; las instrucciones rápidas se eligen al vuelo si el procesador las tiene.
- De dónde sale: compilado aquí desde el código de numpy 2.5.4 con `herramientas/compilar_numpy_antiguo.bat`; `herramientas/poner_numpy_antiguo.py` lo coloca en la compilación.
- Licencia: BSD de tres cláusulas, la de numpy (va dentro de la rueda).
- SHA-256: `18e3e8ae808e5c8f05e7ef61a3d5d3236e9c90e14ca0fb7f797f95146ec295a7`
- Tamaño: 6621278 bytes.
