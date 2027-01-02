"""Vida íntima, solo con el contenido para adultos activado: ligar con cualquiera, aventuras, encuentros
con la pareja, protección y salud sexual.

Todo se cuenta de forma sensual pero sin escenas explícitas: el juego describe el ambiente, el deseo y
lo que cambia después, y deja el resto a la imaginación. Todas las personas son adultas y siempre
pueden decir que no; un no se respeta y no hay ninguna opción para forzar a nadie.
"""
from .aviso_encuentro import Aviso
from .i18n import tr
from . import afinidad_nucleo as AN, citas_entorno, consumibles
import random

from . import embarazo_imprevisto, gente
from .charla import ficha
from . import familia_cuidados, amistades, nucleo_estado as NE, pareja_se_entera
from . import noches, trato_privado
from . import ciclo_vida, vinculos_encuentros, higiene_citas

# Los tipos de noche y la tienda íntima están en los datos (data/datos/noches.json; noches.configurar los pone aquí al
# cargar). Esto es solo la copia de serie por si faltan: una frase por tipo y los preservativos.
TIPOS_SERIE = [
    {"id": "romantico", "nombre": tr("Una noche romántica"), "animo": 24, "horas": 8, "articulo": "velas", "aventura": True,
     "frases": [tr("Cenáis despacio, con velas, y os quedáis hablando hasta que sobran las palabras.")]},
    {"id": "apasionado", "nombre": tr("Una noche apasionada"), "animo": 26, "horas": 8, "articulo": "lenceria", "aventura": True,
     "frases": [tr("No llegáis ni a encender la luz. La ropa va quedando por el pasillo.")]},
    {"id": "jugueton", "nombre": tr("Una noche de risas y juegos"), "animo": 22, "horas": 7, "articulo": "juguete", "aventura": True,
     "frases": [tr("Empezáis de broma, con cosquillas y almohadas, y acabáis sin aliento por otros motivos.")]},
    {"id": "tranquilo", "nombre": tr("Una noche tranquila"), "animo": 20, "horas": 9, "articulo": "aceite",
     "frases": [tr("Un masaje lento, una ducha larga, y os dormís abrazados.")]},
]
ARTICULOS_SERIE = [{"id": "preservativos", "nombre": tr("Caja de preservativos"), "precio": 9, "unidades": 6,
                    "desc": tr("Seis unidades. Evitan sustos: sin ellos, cada encuentro con alguien a quien no conoces bien tiene su riesgo.")}]
# tipo de encuentro: (nombre, lo que se cuenta, ánimo que da, horas); TIPOS, el dato entero; MEJORA, el artículo que lo mejora
ENCUENTROS = {t["id"]: (t["nombre"], list(t["frases"]), t["animo"], t["horas"]) for t in TIPOS_SERIE}
TIPOS = {t["id"]: t for t in TIPOS_SERIE}
ARTICULOS = [dict(a) for a in ARTICULOS_SERIE]
MEJORA = {t["id"]: t["articulo"] for t in TIPOS_SERIE}
GESTOS = {
    "beso": (tr("Darle un beso"), 4, 4, 35, tr("Le das un beso. {n} sonríe y te lo devuelve.")),
    "baile": (tr("Bailar juntos"), 5, 5, 20, tr("Bailáis pegados un par de canciones. {n} se deja llevar.")),
    "masaje": (tr("Darle un masaje"), 6, 5, 45, tr("Le das un masaje en los hombros. {n} cierra los ojos y suspira.")),
    "susurro": (tr("Decirle algo al oído"), 3, 3, 30, tr("Le dices algo al oído. {n} se ríe y te mira de otra manera.")),
}


class Intimidad:
    """Mixin de Partida."""

    def me_atrae(self, genero):
        pref = self.cfg["atraccion"]
        return pref == "todos" or (pref == "mujeres" and genero == "m") or (pref == "hombres" and genero == "h")

    def articulos_intimos(self):
        return ARTICULOS

    def articulo_intimo(self, ident):
        """Un artículo de la tienda íntima por su id (los preservativos, por ejemplo), o None."""
        return next((a for a in ARTICULOS if a["id"] == ident), None)

    def comprar_articulo(self, art):
        j = self.j
        if art.get("duradero") and j.intimos.get(art["id"], 0) > 0:      # lo que no se gasta (la venda, las esposas) se compra una vez
            self.app.son("error")
            self.decir(tr('Ya tienes {lower}. No se gasta.').format(lower=art['nombre'].lower()), True)
            return False
        if not self.pagar(art["precio"]):
            return False
        j.intimos[art["id"]] = j.intimos.get(art["id"], 0) + art.get("unidades", 1)
        self.decir(tr('Compras {lower}. Tienes {v}. Te quedan {dinero} euros.').format(lower=(art['nombre'].lower()), v=(j.intimos[art['id']]), dinero=(j.dinero)), True)
        return True

    # ------------------------------------------------------------- ligar
    def ligar(self, q):
        """Coquetear con una persona de la calle. Puede salir bien, regular o mal; un no es un no."""
        if not familia_cuidados.romance_permitido(self, q):
            return tr("Esta relación solo permite conversaciones familiares y cuidados.")
        j = self.j
        f = ficha(q)
        n = f["nombre"]
        if not self.me_atrae(f["genero"]):
            return tr('{n} no es tu tipo. Lo puedes cambiar en Opciones, Contenido para adultos.').format(n=(n))
        if self.nivel_deterioro() >= 3:                         # muy afectado, nada íntimo (issue 51)
            from .adultos import AJS
            return AJS.frase("frases_sin_consentimiento", n=n)
        respuesta = AN.coquetear(self, q, f, True)
        if respuesta is not None:
            return respuesta
        if f.get("calabazas"):
            return tr('{n} ya te dijo que no. Déjalo estar.').format(n=(n))
        mi_genero = self.cfg["mi_genero"]
        compatible = f["disponible"] and (mi_genero == "x" or mi_genero in f["le_atraen"])
        encanto = f["confianza"] + (j.animo - 50) * 0.3 + min(20, j.reputacion * 0.15) + j.ciudadania * 0.1 + random.uniform(-15, 15)
        self.son("murmullo", xy=(q.x, q.y), vol=0.5)
        f["coqueteos"] = f.get("coqueteos", 0) + 1
        if not compatible or (f["coqueteos"] > 4 and f["confianza"] < 30):
            f["calabazas"] = True
            self._trato(f, -3)
            self.cambiar_animo(-2)
            if f.get("interes") and compatible:
                return tr("{n}: Me gustó coquetear contigo, pero prefiero que seamos amigos.").format(n=n)
            return f"{n}: " + random.choice([tr("Eres muy amable, pero no estoy por la labor."), tr("Gracias, pero tengo pareja."), tr("No eres mi tipo, lo siento. Sin malos rollos.")])
        if encanto < 12:
            self._trato(f, 2)
            return f"{n}: " + random.choice([tr("Uy, qué directo. Primero invítame a algo, ¿no?"), tr("Ja. Tú no pierdes el tiempo. Ya veremos."), tr("No vayas tan deprisa, que acabamos de conocernos.")])
        self._trato(f, 9 if gente.caracter(f["caracter"])["cumplido"] > 5 else 6)
        self.cambiar_animo(3)
        f["interes"] = True
        return f"{n}: " + random.choice([tr("Pues tú tampoco estás nada mal."), tr("Me gusta cómo me miras. Sigue hablando."), tr("¿Siempre eres así, o es que hoy te has levantado con suerte?")]) + tr(" Le gustas.")

    def mostrar_interes(self, q):
        """Sin el contenido para adultos, con la vida sentimental apta para todos: decirle a alguien de la calle que te
        gustaría tener una cita. Lo mismo que coquetear en cuanto a quién puede decir que sí, pero contado sin nada de
        coqueteo, con las frases de los datos (vida.json, encuentros). Un no es un no."""
        if not familia_cuidados.romance_permitido(self, q):
            return tr("Esta relación solo permite conversaciones familiares y cuidados.")
        from .encuentros import AJ
        j = self.j
        f = ficha(q)
        n = f["nombre"]
        if not self.me_atrae(f["genero"]):
            return tr('{n} no es tu tipo.').format(n=n)
        respuesta = AN.coquetear(self, q, f, False)
        if respuesta is not None:
            return respuesta
        if f.get("calabazas"):
            return tr('{n} ya te dijo que no. Déjalo estar.').format(n=(n))
        mi_genero = self.cfg["mi_genero"]
        compatible = f["disponible"] and (mi_genero == "x" or mi_genero in f["le_atraen"])
        encanto = f["confianza"] + (j.animo - 50) * 0.3 + min(20, j.reputacion * 0.15) + j.ciudadania * 0.1 + random.uniform(-15, 15)
        self.son("murmullo", xy=(q.x, q.y), vol=0.5)
        f["coqueteos"] = f.get("coqueteos", 0) + 1
        if not compatible or (f["coqueteos"] > 4 and f["confianza"] < 30):
            f["calabazas"] = True
            self._trato(f, -3)
            self.cambiar_animo(-2)
            return AJ.frase("frases_interes_no", n=n)
        if encanto < 12:
            self._trato(f, 2)
            return AJ.frase("frases_interes_pronto", n=n)
        self._trato(f, 6)
        self.cambiar_animo(2)
        f["interes"] = True
        return AJ.frase("frases_interes_si", n=n)

    def _interes_mutuo(self, f):
        genero = self.cfg["mi_genero"]
        return (f["edad"] >= 18 and f["disponible"] and self.me_atrae(f["genero"])
                and (genero == "x" or genero in f["le_atraen"])
                and bool(f.get("interes")) and not f.get("calabazas") and not f.get("ofendido"))

    def intercambiar_numero(self, q):
        """Daros el número para una cita: esa persona pasa a tu Vida social, con una ficha hecha de lo que sabes de ella
        (nunca lo que habéis hablado), y desde ahí podéis quedar y te puede llamar para invitarte. True si ya lo tenéis."""
        if not familia_cuidados.romance_permitido(self, q):
            return False
        from uuid import uuid4
        from .encuentros import AJ
        f = ficha(q)
        if not self.vida_sentimental() or f["edad"] < 18 or not AN.compatible(self, q):
            return False
        if self.en_servidor:
            self.decir(tr("En un servidor en línea no se pueden intercambiar números para una cita."), True)
            return False
        if f.get("contacto_id") in self.j.relaciones:
            return True
        if not self._interes_mutuo(f) or f["confianza"] < AJ.entero("numero_confianza"):
            self.decir(AJ.frase("frases_numero_no", n=f["nombre"]), True)
            return False
        pid = "contacto_" + uuid4().hex
        pers = vinculos_encuentros.crear_ficha(self, pid, f, q.x, q.y)
        if not pers:
            return False
        f["contacto_id"] = pid
        q._vida_social_id = pid
        if familia_cuidados.local(self) and (getattr(self.j, "ciclo_vida", None) or ciclo_vida.activo(self)):
            ciclo_vida.cuerpo(self, q)
        miembro = NE.ficha(self, q)
        if miembro and not miembro.get("social"):
            miembro["social"] = pid
        if f.get("apuro_id"):
            vinculos_encuentros.anotar(self, pers, f["apuro_id"])
        self.son("movil", cat="interfaz", vol=0.5)
        self.decir(tr("Vida social con {n}").format(n=pers["nombre"]) if miembro
                   else AJ.frase("frases_numero_si", n=pers["nombre"]), True)
        return True

    def puede_proponer(self, q):
        if not familia_cuidados.romance_permitido(self, q):
            return False
        f = ficha(q)
        return (AN.compatible(self, q) and self._interes_mutuo(f) and f["confianza"] >= 35
                and not f.get("solo_amigos") and trato_privado.contacto_disponible(self, q, f))

    def proponer_aventura(self, q, en_hotel=False, *, aqui=False, al_aceptar=None, cita_bano=None):
        """Proponerle a alguien que acaba de conocer pasar la noche juntos. Devuelve True si acepta."""
        if not self.modo_adulto() or not familia_cuidados.romance_permitido(self, q):
            return False
        if aqui and (not citas_entorno.permite(self) or not noches.presencia_actual(self, q=q)):
            return False
        j = self.j
        f = ficha(q)
        n = f["nombre"]
        if not AN.compatible(self, q) or not self._interes_mutuo(f) or not trato_privado.contacto_disponible(self, q, f):
            return False
        if self.sin_consentimiento(n):                           # muy afectado, nada íntimo (issue 51)
            return False
        if trato_privado.buscados(self, q):
            trato_privado.aplazar(self, q)
            return False
        q.__dict__.pop("_cita_aplazada", None)
        if not self.puede_proponer(q):
            self.decir(f"{n}: " + random.choice([tr("Para, para. Todavía no."), tr("No tan rápido. Conóceme un poco más."), tr("Me caes bien, pero no.")]), True)
            self._trato(f, -4)
            return False
        if f["confianza"] + random.uniform(-10, 20) < 45:
            self.decir(f"{n}: " + tr("Hoy no.") if NE.interlocutor(self, q)
                       else tr('{n}: Hoy no. Pero quédate con mi número.').format(n=n), True)
            return False
        from .noches import casa_para_la_noche
        from .mudanza import es_hogar
        lugar_casa = self.lugar_cercano(16)
        casa = lugar_casa if lugar_casa is not None and lugar_casa.tipo == "casa" and es_hogar(self, lugar_casa) else casa_para_la_noche(self)     # la de la puerta, o la nueva (1.8.4, foro)
        if casa is not None and casa.id not in j.propiedades:    # la de tu pareja no es sitio para una aventura: otra tuya, o el hotel
            casa = next((self.mundo.lugares[i] for i in reversed(j.propiedades) if i in self.mundo.lugares and self.mundo.lugares[i].tipo == "casa"), None)
        if aqui:
            sitio, donde, _ = noches.sitio_actual(self)
        elif casa is None or en_hotel:
            donde, sitio = tr("un hotel"), "hotel"
        else:
            donde, sitio = casa.nombre, "casa"
        contexto = noches.contexto_actual(self)

        def valido():
            if not (self.j is j and noches.contexto_actual(self) == contexto
                    and noches.presencia_actual(self, q=q) and self.puede_proponer(q)
                    and not self.sin_consentimiento(n)):
                return False
            if trato_privado.buscados(self, q):
                trato_privado.aplazar(self, q)
                return False
            return True

        aviso = Aviso(self, n, getattr(q, "_vida_social_id", None) or f.get("contacto_id"), q)
        testigo = None

        def en_casa(pid):
            nonlocal testigo
            testigo = pid

        def reservar():
            if aqui:
                return True
            if sitio == "hotel":
                return self.pagar(self.precio("hotel_cita", 70))
            return not self.aventura_en_casa(casa, al_ver=en_casa)

        def continuar():
            if al_aceptar:
                al_aceptar()
            if not aqui:
                self.personas = [x for x in self.personas if x is not q]
            tipos = [t for t in ENCUENTROS if TIPOS.get(t, {}).get("aventura")] or list(ENCUENTROS)      # los tipos de una aventura, en los datos

            def despues():                                          # por la mañana, tras contar la noche
                self.cambiar_reputacion(1)
                if amistades.miembro_nucleo(self, j.pareja):
                    pid = getattr(q, "_vida_social_id", None) or f.get("contacto_id")
                    if not NE.interlocutor(self, q) and not aviso.sustituye_aviso_posterior():
                        if j.pareja == testigo:
                            pareja_se_entera.descubrir(self, {"pid": pid, "tipo": "aventura", "quien": n}, "en_casa")
                        else:
                            self.celos(pid, "aventura", n)
                elif j.pareja:
                    self.celos(tipo="aventura", nombre=n)
                vinculos_encuentros.despedida(self, q, f)
            if not self.encuentro(n, random.choice(tipos), donde, desconocido=True, perfil=f, sitio=sitio, al_terminar=despues,
                                 validar=valido if aqui else None, cita_bano=cita_bano, invitado=q,
                                 vigente=(lambda: noches.presencia_actual(self, q=q, solo_estado=True)) if aqui else None):
                return False
            return True

        def preparar():
            if higiene_citas.ofrecer(self, q, n, valido, continuar, reservar=reservar):
                return True
            return reservar() and continuar()

        return aviso.preguntar(lambda: valido() and preparar()) or preparar()

    # --------------------------------------------------------- encuentros
    def _proteccion(self, desconocido):
        """Usa un preservativo si lo llevas. Sin él, con alguien a quien no conoces hay riesgo."""
        j = self.j
        if consumibles.usar(self, "preservativos", "intimos"):
            return tr(" Habéis tenido cuidado.")
        if desconocido and not j.its and random.random() < 0.12:
            j.its = self.dia
            return tr(" No habéis usado protección.")
        return tr(" No lleváis protección.") if desconocido else ""

    def encuentro(self, nombre, tipo, donde, desconocido=False, pid=None, sintonia=None, perfil=None, escena=None, fantasia=None, sitio=None,
                  validar=None, vigente=None, al_contar=None, al_terminar=None, cita_bano=None, invitado=None):
        """Una noche con alguien. Se cuenta sin detalles explícitos y tiene efectos en el ánimo, la salud y la relación.

        Con la opción «la noche, paso a paso», antes se juega: decides tú qué haces y la otra persona responde. Lo bien
        que os entendáis (sintonía, de 0 a 1) cambia el ánimo que te deja y lo que os acerca.

        Con la opción «escenas privadas con lenguaje directo», antes hay una escena (escenas_privadas.py): la otra persona
        propone, tú decides, y con cada persona puede salir uno de sus relatos. `perfil` es la ficha de alguien de la calle
        (su carácter elige sus relatos) y `escena`, las líneas que cuenta la escena al acabar. Devuelve True si empieza algo.

        `fantasia` es la que habéis acordado probar (noches.py; ya ha dicho que sí) y `sitio`, dónde estáis de verdad (casa,
        hotel, barco, playa): con él la noche toma el ambiente que toque por el sitio, la hora y el tiempo.

        `al_contar` se llama cuando la noche empieza de verdad (ni al abrir el menú, ni si al final decís que no), y
        `al_terminar`, por la mañana, cuando ya han pasado las horas y se ha dicho el día nuevo.
        """
        if validar is not None and not validar():
            return False
        if sitio == "actual" and not citas_entorno.permite(self):
            return False
        if not familia_cuidados.jugador_adulto(self) or (pid and not familia_cuidados.social_vivo(self, pid)):
            return False
        j = self.j
        participante = (self.persona_social(pid) if pid else None) or perfil or {}
        if pid and (participante.get("id") != pid or not noches.atraccion_contacto(self, participante)):
            return False
        if not pid and participante.get("genero") and not self.me_atrae(participante["genero"]):
            return False
        if participante.get("edad", 18) < 18:                  # nunca con menores, por si un mod o unos datos lo intentan
            return False
        if sintonia is None and escena is None and self.sin_consentimiento(nombre):     # muy afectado, nada íntimo (issue 51)
            return False
        apertura = None
        if cita_bano is not None:
            if not cita_bano.vigente() or not noches.activo(self):
                return False
            contacto = pid or participante.get("contacto_id") or getattr(invitado, "_vida_social_id", None)
            al_terminar = cita_bano.al_volver(invitado, contacto, al_terminar)

            def apertura():
                return cita_bano.inicio(nombre, participante, invitado, contacto)

        fant = noches.fantasia(self, fantasia) if fantasia and pid and noches.activo(self) else None
        if fant is None and escena is None and sintonia is None and self.cfg["escenas_directas"] and self.modo_adulto() and not self.en_servidor:
            from .escenas_privadas import escena_de, ofrecer
            if escena_de(self, tipo) is not None:
                self._a_la_partida(conservar_escena=validar is not None)
                self.son("puerta_entrar", cat="interfaz", vol=0.6)
                if ofrecer(self, nombre, tipo, donde, lambda lineas, s: self.encuentro(nombre, tipo, donde, desconocido, pid, sintonia=s, perfil=perfil, escena=lineas, sitio=sitio, validar=validar, vigente=vigente,
                                               al_contar=al_contar, al_terminar=al_terminar),
                           participante=participante, pid=pid, apertura=apertura, validar=validar):
                    return True
        if self.cfg["noche_por_pasos"] and sintonia is None and escena is None:
            from .laboratorio import Noche
            self._a_la_partida(conservar_escena=validar is not None)
            self.son("puerta_entrar", cat="interfaz", vol=0.6)
            Noche(self, nombre, donde, lambda s: self.encuentro(nombre, tipo, donde, desconocido, pid, sintonia=s, perfil=perfil, fantasia=fantasia, sitio=sitio, validar=validar, vigente=vigente,
                                               al_contar=al_contar, al_terminar=al_terminar),
                  habitual=participante.get("ritmo")).empezar(apertura() if apertura else "")
            return True
        if tipo not in ENCUENTROS:                              # un tipo que un mod ha quitado: el primero que haya
            tipo = next(iter(ENCUENTROS))
        if al_contar:
            al_contar()
        titulo, frases, animo, horas = ENCUENTROS[tipo]
        if sintonia is not None:
            animo = int(animo * (0.6 + 0.6 * sintonia))
            if pid:
                self.sumar_afinidad(pid, int(round(6 * sintonia)))
        extra = ""
        if fant is not None:                                    # la fantasía: lo suyo se gasta, si se gasta (la venda o las esposas no)
            art = self.articulo_intimo(fant.get("articulo")) if fant.get("articulo") else None
            if art and not art.get("duradero"):
                consumibles.usar(self, art["id"], "intimos")
        else:
            mejora = MEJORA.get(tipo)
            if mejora and consumibles.usar(self, mejora, "intimos"):
                animo += noches.AJ.entero("articulo_animo")
                art = self.articulo_intimo(mejora) or {}
                extra = (" " + str(art["frase_noche"])) if art.get("frase_noche") else ""
                if pid:
                    self.sumar_afinidad(pid, noches.AJ.entero("articulo_afinidad"))
        # el ambiente, por el sitio, la hora a la que empieza y el tiempo que hace
        amb = noches.elegir_ambiente(self, sitio) if escena is None else None
        amb_txt = ""
        if amb is not None:
            amb_txt = noches.frase_de(self, "ambiente:" + str(amb["id"]), amb.get("frases"), nombre) + " "
            try:
                horas = float(amb.get("horas") or horas)
                animo += int(amb.get("animo", 0) or 0)
            except (TypeError, ValueError):
                pass
            if amb.get("sonido") and amb["sonido"] in self.mez.sonidos:
                self.son(amb["sonido"], cat="interfaz", vol=0.5)
        if fant is not None:
            titulo = str(fant["nombre"])
            frase = noches.frase_de(self, "fantasia:" + str(fant["id"]), fant.get("frases"), nombre) or noches.frase_de(self, "noche:" + tipo, frases, nombre)
        else:
            frase = noches.frase_de(self, "noche:" + tipo, frases, nombre)
        primera = tr('{titulo} con {nombre}, en {donde}. {choice}{extra}').format(titulo=(titulo), nombre=(nombre), donde=(donde), choice=(amb_txt + frase), extra=(extra))
        if sitio == "actual":
            texto = citas_entorno.relato(self, citas_entorno.actual(self), nombre)
            if texto:
                if escena:
                    escena = [texto, *escena]
                else:
                    primera = texto + " " + primera
        if apertura:
            primera = apertura() + primera
        nh = getattr(self, "_noche_hijo", None)                 # buscar un hijo en la noche: solo vale para la noche con quien se habló
        self._noche_hijo = None
        cuenta = dict(nombre=nombre, desconocido=desconocido, escena=escena, horas=horas, animo=animo, primera=primera, extra=extra,
                      hijo=nh[1] if nh and pid and nh[0] == pid else None, validar=validar, vigente=vigente, al_terminar=al_terminar)
        res = noches.resultado(self, pid, participante, fant) if fant is not None else None
        if res == "para":                                       # no era lo suyo: pide parar, y se para (no hay opción de seguir)
            self._pedir_parar(pid, participante, fant, cuenta)
            return True
        despues = ""
        if res:
            mas, despues = noches.aplicar_resultado(self, pid, participante, fant, res)
            cuenta["animo"] += mas
        terminado = self._contar_noche(despues=despues, **cuenta)
        return terminado if validar is not None else True

    def _pedir_parar(self, pid, pers, fant, cuenta):
        """A mitad de una fantasía que no era lo suyo, la otra persona pide parar. Se para siempre: lo que eliges es cómo."""
        from .menus import Menu, Opcion
        self._a_la_partida(conservar_escena=cuenta.get("validar") is not None)
        self.son("noche_para", cat="interfaz", vol=0.8)
        n = cuenta["nombre"]

        def parar(preguntando):
            if cuenta.get("validar") is not None and not cuenta["validar"]():
                self.app.cerrar(m)
                return
            self.app.cerrar(m)
            mas, despues = noches.aplicar_resultado(self, pid, pers, fant, "para", preguntando=preguntando)
            cuenta["animo"] = max(0, cuenta["animo"] // 2 + mas)
            self._contar_noche(despues=despues, **cuenta)
        m = Menu(self.app, cuenta["primera"] + " " + noches.AJ.frase("frases_para", n=n), [
            Opcion(tr("Parar en seco y preguntarle si está bien"), lambda: parar(True),
                   ayuda=tr("Un para se respeta siempre. Preguntarle cómo está es lo que más os acerca después.")),
            Opcion(tr("Parar sin decir nada"), lambda: parar(False), ayuda=tr("Paras, pero no preguntas."))], escapable=False)
        self.app.abrir(m)

    def _contar_noche(self, nombre, desconocido, escena, horas, animo, primera, extra="", despues="", hijo=None, validar=None, vigente=None, al_terminar=None):
        """Primero se cuenta la noche; después pasan las horas, al menos hasta la mañana, y se dice el día nuevo; y lo último,
        cómo amaneces. Saltarse la escena con Escape no cambia nada de esto. `hijo` es lo que elegisteis antes
        (menus_familia.antes_de_la_noche): «intentar», «proteccion», «sin» o None."""
        from .menus import Dialogo
        if validar is not None and not validar():
            return False
        j = self.j
        if validar is not None:
            contexto = noches.contexto_actual(self)
        if hijo == "intentar":                                  # lo intentáis: sin preservativo, y a medianoche se sabrá
            proteccion = tr(" Esta noche buscáis un hijo.")
            if hasattr(self, "fam"):
                self.fam()["intento"] = self.dia
        elif hijo == "sin":
            proteccion = tr(" Esta vez, sin protección.") if embarazo_imprevisto.activo(self) else ""
        else:
            proteccion = self._proteccion(desconocido)
        if hijo in ("sin", "proteccion"):                       # sin buscarlo también puede llegar, con la opción (embarazo_imprevisto.py)
            self.sis.embarazo_imprevisto.apuntar(hijo)
        j.salud = j.salud_max
        j.stats["noches"] = j.stats.get("noches", 0) + 1
        if desconocido:
            j.stats["aventuras"] = j.stats.get("aventuras", 0) + 1
        self.son("puerta_entrar", cat="interfaz", vol=0.6)
        self.son("noche_juntos", cat="interfaz")
        self._a_la_partida(conservar_escena=validar is not None)
        if escena:                                              # la escena privada: lo que ha contado, y la mañana
            primera_escena, *resto = escena
            lineas = [primera_escena + proteccion + extra, *resto]
        else:
            lineas = [primera, tr("Lo que pasa después es solo vuestro.") + proteccion]
        self.app.abrir(Dialogo(self.app, [(tr("Narrador"), x) for x in lineas], lambda: self._amanecer(
            horas, animo, despues, al_terminar, j, contexto if validar is not None else None, vigente)))
        return True

    def _amanecer(self, horas, animo, despues, al_terminar, j, contexto, vigente):
        """La noche ya se ha contado: pasan las horas (con ellas, el día nuevo y lo que trae) y se dice cómo amaneces."""
        if self.j is not j or self.transicion or j.salud <= 0:
            return
        horas, hasta_manana = noches.horas_hasta_la_manana(self, horas)
        self.pasar_horas(horas, dormir=True)
        if self.j is not j or j.salud <= 0 or self.transicion or getattr(self.app, "partida", self) is not self:
            return
        if contexto is not None and (noches.contexto_actual(self) != contexto or vigente is not None and not vigente()):
            return
        self.j.salud = self.j.salud_max
        self.cambiar_animo(animo)
        if despues:
            self.decir(despues)
        texto = tr("Por la mañana, son las {hora_txt} y te sientes {animo_txt}.") if hasta_manana else tr("Al levantaros, son las {hora_txt} y te sientes {animo_txt}.")
        self.decir(texto.format(hora_txt=self.hora_txt(), animo_txt=self.animo_txt()))
        if al_terminar:
            al_terminar()

    def _a_la_partida(self, conservar_escena=False):
        """Cierra los menús abiertos (el móvil, la charla) para que la noche se cuente sobre el juego."""
        escena = getattr(self, "_combate_interior", None)
        destino = escena if conservar_escena and escena in self.app.pila and not escena.terminada else self
        while len(self.app.pila) > 1 and self.app.pila[-1] is not destino:
            if conservar_escena:
                self.app.cerrar(self.app.pila[-1])
            else:
                self.app.pila.pop()
        self.app.teclas.clear()

    def gesto(self, pid, pers, clave):
        """Un gesto de cariño con alguien con quien tienes una relación: beso, baile, masaje o un susurro."""
        nombre, afin, animo, minimo, frase = GESTOS[clave]
        r = self.relacion(pid)
        if self.hielo_ex(r):                                     # recién rota la relación, ni se te ocurra (issue 41)
            self.decir(self.frase_hielo("gesto", pers), True)
            return False
        if self.sin_consentimiento(pers["nombre"]):              # muy afectado, nada íntimo (issue 51)
            return False
        if r["afinidad"] < minimo and self.j.pareja != pid and not amistades.miembro_nucleo(self, pid):
            self.decir(tr('{nombre} se aparta con una sonrisa. Todavía es pronto para eso.').format(nombre=(pers['nombre'])), True)
            return False
        if self.apesta():                                        # oliendo mal, nada de besos (necesidades.py)
            from .necesidades import AJ as NEC
            self.decir(NEC.frase("frases_gesto_sucio", n=pers["nombre"]), True)
            return False
        if self._hecho_hoy(r, "gesto_" + clave) and not amistades.miembro_nucleo(self, pid):
            self.decir(tr("Eso ya lo habéis hecho hoy. No hay que gastarlo."), True)
            return False
        if clave == "masaje" and consumibles.usar(self, "aceite", "intimos"):
            afin += 3
        self.sumar_afinidad(pid, afin)
        self.cambiar_animo(animo)
        self.son("cita" if clave != "beso" else "afinidad_sube", cat="interfaz", vol=0.7)
        self.decir(frase.format(n=pers["nombre"]) + tr(' Ahora {afinidad_txt}.').format(afinidad_txt=(self.afinidad_txt(r))), True)
        if clave != "susurro":                                   # un beso o un baile con otra persona también se ven (encuentros.py)
            self.celos(pid, "gesto")
        return True

    # ------------------------------------------------------------- salud
    def dia_intimidad(self):
        """Cada medianoche: una infección sin tratar baja el ánimo y, si tienes pareja, acaba sabiéndose."""
        j = self.j
        if not j.its:
            return
        dias = self.dia - j.its
        if dias >= 2:
            self.cambiar_animo(-4)
            if dias == 2:
                self.decir(tr("Notas molestias desde hace un par de días. Deberías pasar por una farmacia o un hospital a hacerte una prueba."))
            if dias >= 5 and j.pareja:
                pers = self.persona_social(j.pareja)
                if pers:
                    self.sumar_afinidad(j.pareja, -20)
                    self.decir(tr('{nombre} se ha enterado de lo tuyo y no le ha hecho ninguna gracia.').format(nombre=(pers['nombre'])))

    def prueba_y_tratamiento(self):
        """En farmacias y hospitales: prueba gratuita y, si hace falta, tratamiento."""
        j = self.j
        if not j.its:
            self.decir(tr("Te haces la prueba. Todo está bien."), True)
            return True
        coste = self.precio("tratamiento_its", 120)
        if not self.pagar(coste):
            return False
        j.its = 0
        self.son("curar", cat="interfaz")
        self.cambiar_animo(5)
        self.decir(tr('La prueba da positivo. Te ponen tratamiento por {coste} euros y en unos días estarás bien. La próxima vez, con protección.').format(coste=(coste)), True)
        return True

    def estado_intimo_txt(self):
        j = self.j
        partes = []
        if j.intimos.get("preservativos", 0):
            partes.append(tr('llevas {preservativos} preservativos').format(preservativos=(j.intimos['preservativos'])))
        if j.its and self.dia - j.its >= 2:
            partes.append(tr("tienes molestias que deberías mirarte"))
        return ". ".join(partes).capitalize() + "." if partes else ""
