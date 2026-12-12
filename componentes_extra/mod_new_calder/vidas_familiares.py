"""Añade el barrio y las vidas de los abuelos sin mezclar personas del presente."""
import json
from pathlib import Path


def _parentesco(valor):
    if isinstance(valor, str):
        return valor.replace("bisabuel", "abuel").replace("bisniet", "niet")
    if isinstance(valor, list):
        return [_parentesco(v) for v in valor]
    if isinstance(valor, dict):
        return {k: _parentesco(v) for k, v in valor.items()}
    return valor


def ampliar(crudo):
    salida = _parentesco(crudo)
    with Path(__file__).with_name("familia.json").open(encoding="utf-8") as f:
        familia = json.load(f)
    salida["mapas"][0]["lugares"].append(familia["salida"])
    salida["mapas"].append(familia["mapa"])
    return salida
