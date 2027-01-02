"""Las fiestas que se celebran ahora (fiestas.fi_ahora) se miran varias veces en cada fotograma: fuera de sus horas no se
echan las cuentas del calendario, y dentro salen las mismas, también las que pasan de la medianoche."""
from ayudas import partida
from juego import fiestas


def test_las_fiestas_de_ahora_son_las_de_su_dia_y_su_hora_y_de_madrugada_no_se_mira_el_calendario_de_mas(robot):
    p = partida(robot)
    horas = [h / 2.0 for h in range(48)]
    vistas, cruzan = set(), set()
    for dia in range(1, 130):
        p.dia = dia
        hoy, ayer = {f["id"]: p.fi_es_dia(f, dia) for f in fiestas.FIESTAS}, {f["id"]: p.fi_es_dia(f, dia - 1) for f in fiestas.FIESTAS}
        for h in horas:
            p.reloj = h * 60.0
            bien = []
            for f in fiestas.FIESTAS:
                a, b = f["hora_desde"], f["hora_hasta"]
                if hoy[f["id"]] and h >= a and (b <= a or h < b):
                    bien.append(f["id"])
                elif b <= a and ayer[f["id"]] and h < b:
                    bien.append(f["id"])
                    cruzan.add(f["id"])
            assert [f["id"] for f in p.fi_ahora(solo_aqui=False)] == bien, (dia, h)
            vistas.update(bien)
    assert len(vistas) >= 3 and cruzan
    consultas = []
    p.fi_es_dia = lambda f, dia: consultas.append((f["id"], dia)) or False
    for h in horas:
        p.reloj = h * 60.0
        del consultas[:]
        p.fi_ahora(solo_aqui=False)
        en_hora = sum((h >= f["hora_desde"]) + (h < f["hora_hasta"]) if f["hora_hasta"] <= f["hora_desde"] else f["hora_desde"] <= h < f["hora_hasta"] for f in fiestas.FIESTAS)
        assert len(consultas) == en_hora, h
