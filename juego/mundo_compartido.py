"""Cajas y existencias únicas del mundo, independientes del cuerpo que se controla."""
import copy

from .subsistemas import Estado

CLAVES = ("redes_municipales", "patrimonio", "bienestar_social", "comercio_local_datos",
          "reparto_leche_datos", "trapero_datos", "apoyos_movilidad",
          "empresa_temporal", "produccion_sustancias", "comida_peligrosa", "nucleo_leal", "interiores_fisicos", "rutinas_vehiculos", "herencias_hogares", "negocios_operacion_datos", "vuelos_npc",
          "cronicas_sobrenaturales", "asambleas_civicas")


def campos(j):
    for estado in vars(j).values():
        if isinstance(estado, Estado):
            for atributo, clave, _ in estado.CAMPOS:
                if clave in CLAVES:
                    yield estado, atributo, clave


def capturar(j):
    return {clave: copy.deepcopy(getattr(estado, atributo))
            for estado, atributo, clave in campos(j)}


def restaurar(j, datos):
    if not isinstance(datos, dict):
        return
    for estado, atributo, clave in campos(j):
        if clave in datos:
            setattr(estado, atributo, copy.deepcopy(datos[clave]))
