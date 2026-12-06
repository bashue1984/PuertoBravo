"""Lo que esquiva.py guarda del protagonista, en j.esquiva (1.8.5, foro 999 a 1001): cómo va lo tuyo con la persona que
no se deja conquistar. La fase (0, aún no la has visto; 1, la has visto; 2, habéis hablado; 3, te reconoce; 4, te ha
dado su número), si es hombre o mujer, la confianza que te tiene antes de darte su número, dónde anda hoy, las pruebas
que te ha puesto y si se ha ido para siempre."""
from .subsistemas import Estado


class EstadoEsquiva(Estado):
    CAMPOS = (("fase", "esq_fase", 0),
              ("genero", "esq_genero", ""),              # «m» o «h», según lo que te atrae; se decide al verla por primera vez
              ("confianza", "esq_confianza", 0),         # de 0 a 100, hasta que te da su número
              ("sitio", "esq_sitio", ""),                # dónde anda hoy («lugar@desde-hasta»), o nada si hoy no sale
              ("dia_sitio", "esq_dia_sitio", -1),        # el día de ese sitio
              ("visto", "esq_visto", -99),               # el último día en que salió a algún sitio
              ("hablado", "esq_hablado", -1),            # el último día en que hablasteis: una vez al día
              ("fuera_hasta", "esq_fuera_hasta", 0),     # hasta qué día no se deja ver, tras algo que no le ha gustado
              ("encuentros", "esq_encuentros", 0),
              ("vistas", "esq_vistas", []),              # las escenas que ya habéis tenido, para no repetirlas
              ("prueba", "esq_prueba", {}),              # la cita a la que te ha citado: {"lugar", "dia", "hora"}
              ("pruebas", "esq_pruebas", 0),             # las que has cumplido
              ("fallos", "esq_fallos", 0),               # las que no
              ("aviso", "esq_aviso", False),             # el rumor del principio, ya dicho
              ("perdida", "esq_perdida", False))         # se ha ido para siempre: rompisteis
