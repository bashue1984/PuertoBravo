"""Cómo se dicen las cantidades, en un solo sitio para todo el juego.

Antes cada módulo tenía su propia función euros() y no todas decían lo mismo: unas decían «1 euros» y otras daban el
número solo. Las nuevas usan estas; las copias locales que quedan se van pasando aquí al tocar cada módulo
(pruebas/test_formato.py no deja que haya más)."""
from .i18n import tr


def euros(n):
    """«1 euro» o «N euros», en euros enteros: los céntimos se cortan, como hacían casi todas las copias."""
    n = int(n)
    return tr("1 euro") if n == 1 else tr("{n} euros").format(n=n)
