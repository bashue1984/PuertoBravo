"""Optional local business contracts and automatic management.

All prices are real existing game prices. Contract principal and upgrade escrow
live inside Jugador.honra, so the stock player save schema remains compatible.
"""
import copy

from .cheats import text

KEY = "cheat_business_finance"


def amount(value):
    try:
        return max(0, int(value))
    except (TypeError, ValueError, OverflowError):
        return 0


class BusinessFinance:
    def business_finance_local(self):
        return not self.en_servidor and not self.online_activo()

    def business_finance_state(self, create=False):
        h = self.j.honra
        state = h.get(KEY)
        if not isinstance(state, dict):
            if not create:
                return None
            state = h[KEY] = {"v": 1, "debts": {}, "funds": 0, "managed": []}
        state.setdefault("v", 1)
        if not isinstance(state.get("debts"), dict):
            state["debts"] = {}
        state["funds"] = amount(state.get("funds"))
        if not isinstance(state.get("managed"), list):
            state["managed"] = []
        for ident, debt in list(state["debts"].items()):
            if not isinstance(debt, dict):
                state["debts"][ident] = {"principal": amount(debt), "remaining": amount(debt)}
            else:
                debt["principal"] = amount(debt.get("principal"))
                debt["remaining"] = amount(debt.get("remaining"))
        return state

    def business_finance_balance(self, l=None):
        state = self.business_finance_state()
        if not state:
            return 0
        if l is not None:
            return amount(state["debts"].get(l.id, {}).get("remaining"))
        return sum(amount(d.get("remaining")) for d in state["debts"].values())

    def business_finance_txt(self, l=None):
        state = self.business_finance_state()
        debt = self.business_finance_balance(l)
        escrow = amount(state.get("funds")) if state else 0
        return text("Compra a plazos: quedan {debt} euros. Reservados para mejoras: {escrow} euros.",
                    "Hire purchase: {debt} euros remaining. Reserved for upgrades: {escrow} euros.").format(debt=debt, escrow=escrow)

    def business_finance_buy(self, l):
        if not self.business_finance_local() or not self.cheat_on("cheat_financiar"):
            return False
        if l.tipo != "negocio" or self.lugares.get(l.id) is not l or l.id in self.j.propiedades:
            return False
        state = self.business_finance_state(create=True)
        if l.id in state["debts"] and amount(state["debts"][l.id].get("remaining")):
            return False
        owner = self.business_npc_owner(l)
        price = self.business_sale_price(l)
        if owner is not None and (owner.get("dead") or not price):
            return False
        # Ownership and principal are recorded together before collecting any money.
        state["debts"][l.id] = {"principal": price, "remaining": price}
        if owner is not None:
            state["debts"][l.id]["seller"] = owner["id"]
            self._business_npc_release(l, owner)
        self.j.propiedades.append(l.id)
        self.hon_emp(l)
        if l.id not in state["managed"]:
            state["managed"].append(l.id)
        self.j.stats["negocios_financiados"] = amount(self.j.stats.get("negocios_financiados")) + 1
        self.business_finance_step()
        self.son("mision_ok", cat="interfaz")
        self.decir(text("{name} es tuyo sin entrada. Precio total: {price} euros. Todo el dinero disponible y los ingresos pagan primero esta deuda; no hay intereses.",
                        "{name} is yours with no down payment. Total price: {price} euros. Available money and income repay this debt first; no interest is added.").format(name=l.nombre, price=price), True)
        return True

    def _business_finance_available(self):
        return amount(self.j.dinero) + amount(self.j.banco) + sum(amount(n) for n in self.j.cajas.values())

    def _business_finance_collect(self, requested):
        """Move existing cash, bank money and business tills; never create income."""
        remaining = amount(requested)
        collected = 0
        for key in ("dinero", "banco"):
            n = min(remaining, amount(getattr(self.j, key)))
            setattr(self.j, key, getattr(self.j, key) - n)
            collected += n
            remaining -= n
        for ident in sorted(self.j.cajas):
            n = min(remaining, amount(self.j.cajas[ident]))
            self.j.cajas[ident] -= n
            collected += n
            remaining -= n
        return collected

    def _business_finance_refund(self, state):
        funds = amount(state.get("funds"))
        state["funds"] = 0
        self.j.dinero += funds

    def _business_finance_staff(self, businesses, state):
        if not self.cheat_on("cheat_personal_auto"):
            return
        for l in businesses:
            e = self.hon_emp(l)
            maximum = max(0, int(self.hon_max_empleados(e)))
            missing = max(0, maximum - amount(e.get("emp")))
            if missing:
                # Stock staff have no joining charge; their normal daily wages
                # continue to be deducted by ingreso_negocio.
                e["emp"] = maximum
                self.decir(text("{name}: contratas automaticamente a {n} empleados. Se mantienen sus sueldos normales.",
                                "{name}: automatically hired {n} staff. Their normal wages still apply.").format(name=l.nombre, n=missing))
            if not e.get("encargado"):
                self.hon_encargado(l)
            if l.id not in state["managed"]:
                state["managed"].append(l.id)

    def _business_finance_upgrade(self, businesses):
        if not self.cheat_on("cheat_mejoras_auto"):
            return None
        for l in businesses:
            if self.hon_mejora_motivo(l):
                continue
            e = self.hon_emp(l)
            m = self.hon_mejora(int(e["nivel"]) + 1)
            if m:
                return l, m, amount(self.hon_mejora_coste(l, m))
        return None

    def business_finance_step(self, automatic=True):
        """Settle principal before free staff hiring and fully funded upgrades.

        pagar uses automatic=False to reserve income without changing a business
        level halfway through an existing manual transaction.
        """
        if not self.business_finance_local() or getattr(self, "_business_finance_running", False):
            return
        enabled = self.cheat_on("cheat_personal_auto") or self.cheat_on("cheat_mejoras_auto")
        state = self.business_finance_state(create=enabled)
        if state is None:
            return
        self._business_finance_running = True
        try:
            for ident, debt in state["debts"].items():
                remaining = amount(debt.get("remaining"))
                if not remaining:
                    continue
                paid = min(remaining, state["funds"])
                state["funds"] -= paid
                paid += self._business_finance_collect(remaining - paid)
                debt["remaining"] = remaining - paid
                if paid:
                    if debt.get("seller"):
                        seller = self._business_market()["actors"].get(debt["seller"])
                        if seller is not None:
                            seller["wallet"] = amount(seller.get("wallet")) + paid
                    self.j.stats["negocios_deuda_pagada"] = amount(self.j.stats.get("negocios_deuda_pagada")) + paid
                if debt["remaining"]:
                    return
            businesses = sorted(self.negocios_tuyos(), key=lambda l: l.id)
            if not automatic:
                if self._business_finance_upgrade(businesses):
                    state["funds"] += self._business_finance_collect(self._business_finance_available())
                else:
                    self._business_finance_refund(state)
                return
            self._business_finance_staff(businesses, state)
            while True:
                target = self._business_finance_upgrade(businesses)
                if target is None:
                    self._business_finance_refund(state)
                    return
                l, m, cost = target
                state["funds"] += self._business_finance_collect(max(0, cost - state["funds"]))
                if state["funds"] < cost:
                    return
                # Qualification, reputation and price are checked again before
                # committing. No level is gained from a partially funded queue.
                if self.hon_mejora_motivo(l):
                    continue
                state["funds"] -= cost
                self.hon_aplicar_mejora(l, m)
                if l.id not in state["managed"]:
                    state["managed"].append(l.id)
                self._business_finance_staff(businesses, state)
        finally:
            self._business_finance_running = False

    def business_finance_ngplus(self, previous):
        """Keep contracts and the businesses that secure them in every NG+."""
        old = previous.get("honra", {}).get(KEY)
        if not isinstance(old, dict):
            return
        self.j.honra[KEY] = copy.deepcopy(old)
        old_market = previous.get("desguace", {}).get("market")
        if isinstance(old_market, dict) and not self.j.desguace.get("market"):
            self.j.desguace["market"] = copy.deepcopy(old_market)
        state = self.business_finance_state()
        tracked = set(state["debts"]) | set(state["managed"])
        owned = set(previous.get("propiedades", []))
        for ident in tracked & owned:
            if ident not in self.j.propiedades:
                self.j.propiedades.append(ident)
            e = previous.get("empresa", {}).get(ident)
            if isinstance(e, dict):
                self.j.empresa[ident] = copy.deepcopy(e)
                self.j.empresa[ident]["visto"] = self.dia
                if "atendido" in self.j.empresa[ident]:
                    self.j.empresa[ident]["atendido"] = self.dia

    def _business_market(self):
        from .vehicle_market import market_state
        state = market_state(self)
        state.setdefault("business_owners", {})
        state.setdefault("business_offers", {})
        state.setdefault("business_player_offers", {})
        return state

    def business_npc_owner(self, l):
        if not self.business_finance_local():
            return None
        market = self._business_market()
        ident = market["business_owners"].get(l.id)
        return market["actors"].get(ident)

    def business_sale_price(self, l):
        owner = self.business_npc_owner(l)
        if owner is None:
            return amount(l.get("precio", 0))
        if owner.get("dead"):
            return 0
        return amount(self._business_market()["business_offers"].get(l.id))

    def _business_npc_release(self, l, owner):
        self._business_npc_settle(owner, l)
        market = self._business_market()
        e = owner.setdefault("business_state", {}).pop(l.id, None)
        owner["businesses"] = [ident for ident in owner.get("businesses", []) if ident != l.id]
        market["business_owners"].pop(l.id, None)
        market["business_offers"].pop(l.id, None)
        if isinstance(e, dict):
            e = copy.deepcopy(e)
            e.pop("paid_day", None)
            self.j.empresa[l.id] = e
        return e

    def business_player_buy_npc(self, l):
        owner = self.business_npc_owner(l)
        price = self.business_sale_price(l)
        if owner is None or owner.get("dead") or not price or l.id in self.j.propiedades:
            return False
        if not self.pagar_sin_fiar(price):
            return False
        owner["wallet"] = amount(owner.get("wallet")) + price
        self._business_npc_release(l, owner)
        self.j.propiedades.append(l.id)
        self.hon_emp(l)
        return True

    def business_player_offer(self, l):
        if not self.business_finance_local() or not self.cheat_on("cheat_negocios_npc") or l.id not in self.j.propiedades or self.business_finance_balance(l):
            return False
        offers = self._business_market()["business_player_offers"]
        if l.id in offers:
            del offers[l.id]
        else:
            offers[l.id] = amount(l.get("precio", 0))
        return True

    def business_npc_offer(self, actor_id, l, price=None):
        if not self.business_finance_local() or not self.cheat_on("cheat_negocios_npc"):
            return False
        market = self._business_market()
        actor = market["actors"].get(actor_id)
        if not actor or actor.get("dead") or market["business_owners"].get(l.id) != actor_id:
            return False
        price = amount(l.get("precio", 0) if price is None else price)
        if not price:
            return False
        market["business_offers"][l.id] = price
        return True

    def _business_npc_state(self, actor, l):
        from .honrado import AJ
        return actor.setdefault("business_state", {}).setdefault(l.id, {
            "nivel": 1, "emp": 0, "rep": AJ("rep_inicial"), "precios": "normales", "horario": "normal",
            "tapadera": False, "visto": self.dia, "dano": 0, "paid_day": self.dia})

    def business_npc_buy(self, actor_id, l):
        if not self.business_finance_local() or not self.cheat_on("cheat_negocios_npc") or l.tipo != "negocio":
            return False
        market = self._business_market()
        actor = market["actors"].get(actor_id)
        if actor is None or actor.get("dead") or self.lugares.get(l.id) is not l:
            return False
        old_owner = self.business_npc_owner(l)
        if old_owner is actor or (old_owner and old_owner.get("dead")):
            return False
        player_owned = l.id in self.j.propiedades
        if player_owned:
            price = amount(market["business_player_offers"].get(l.id))
            if not price or self.business_finance_balance(l):
                return False
        elif old_owner:
            price = amount(market["business_offers"].get(l.id))
            if not price:
                return False
        else:
            price = amount(l.get("precio", 0))
        if amount(actor.get("wallet")) < price:
            return False
        # All checks precede the real wallet transfer and ownership change.
        actor["wallet"] = amount(actor.get("wallet")) - price
        enterprise = None
        if player_owned:
            self.j.propiedades.remove(l.id)
            enterprise = self.j.empresa.pop(l.id, None)
            market["business_player_offers"].pop(l.id, None)
            till = amount(self.j.cajas.pop(l.id, 0))
            self.dar_dinero(price + till, text("Venta de negocio a {name}", "Business sold to {name}").format(name=actor["name"]))
        elif old_owner:
            self._business_npc_settle(old_owner, l)
            old_owner["wallet"] = amount(old_owner.get("wallet")) + price
            enterprise = old_owner.setdefault("business_state", {}).pop(l.id, None)
            old_owner["businesses"] = [ident for ident in old_owner.get("businesses", []) if ident != l.id]
        actor.setdefault("businesses", []).append(l.id)
        if isinstance(enterprise, dict):
            actor.setdefault("business_state", {})[l.id] = copy.deepcopy(enterprise)
        self._business_npc_state(actor, l)["paid_day"] = self.dia
        market["business_owners"][l.id] = actor_id
        market["business_offers"].pop(l.id, None)
        return True

    def business_npc_sell(self, seller_id, buyer_id, l):
        owner = self.business_npc_owner(l)
        if owner is None or owner.get("dead") or owner["id"] != seller_id:
            return False
        return self.business_npc_buy(buyer_id, l)

    def _business_npc_income(self, l, e):
        from .honrado import AJ, _n
        base = amount(l.get("ingresos", 0))
        m = self.hon_mejora(int(e.get("nivel", 1)))
        gross = base * (1.0 + (_n(m, "ingresos") if m else 0.0) / 100.0)
        gross *= 1.0 + amount(e.get("emp")) * AJ("empleado_rinde") / 100.0
        gross *= self.hon_rep_factor(e)
        gross *= 1.0 + {"bajos": -AJ("precios_bajos_ingreso"), "altos": AJ("precios_altos_ingreso")}.get(e.get("precios"), 0.0) / 100.0
        if e.get("horario") == "ampliado" and e.get("emp"):
            gross *= 1.0 + AJ("horario_ingreso") / 100.0
        if amount(e.get("dano")):
            gross *= 1.0 - AJ("extorsion_dano") / 100.0
        wages = int(amount(e.get("emp")) * base * AJ("empleado_sueldo") / 100.0)
        if e.get("encargado"):
            wages += int(base * AJ("encargado_sueldo") / 100.0)
        return max(0, int(gross) - wages)

    def _business_npc_manage(self, actor, l, e):
        if actor.get("dead"):
            return
        from .honrado import _n
        if self.cheat_on("cheat_personal_auto"):
            e["emp"] = max(0, int(e.get("nivel", 1)) + 1)
            e["encargado"] = True
        if not self.cheat_on("cheat_mejoras_auto"):
            return
        while True:
            m = self.hon_mejora(int(e.get("nivel", 1)) + 1)
            if not m:
                return
            title = m.get("titulo")
            qualifications = actor.get("titulos", {})
            if title and not isinstance(qualifications.get(title), dict):
                return
            if title and not qualifications[title].get("ok"):
                return
            if not self.cheat_on("cheat_negocios") and amount(actor.get("ciudadania")) < _n(m, "prestigio"):
                return
            cost = amount(self.hon_mejora_coste(l, m))
            if amount(actor.get("wallet")) < cost:
                return
            actor["wallet"] -= cost
            e["nivel"] = int(e.get("nivel", 1)) + 1
            if self.cheat_on("cheat_personal_auto"):
                e["emp"] = e["nivel"] + 1

    def _business_npc_settle(self, actor, l):
        """Credit production once, before any sale changes ownership/calendar."""
        if actor.get("dead"):
            return
        e = self._business_npc_state(actor, l)
        last = amount(e.get("paid_day", self.dia))
        days = max(0, self.dia - last)
        e["paid_day"] = max(self.dia, last)
        if days:
            actor["wallet"] = amount(actor.get("wallet")) + self._business_npc_income(l, e) * days

    def business_npc_ngplus_clock(self):
        """Run after market carry-over; old calendar dates never block income."""
        market = self._business_market()
        for actor in market["actors"].values():
            for e in actor.get("business_state", {}).values():
                if isinstance(e, dict):
                    e["paid_day"] = self.dia
                    e["visto"] = self.dia
                    if "atendido" in e:
                        e["atendido"] = self.dia

    def business_npc_daily(self):
        if not self.business_finance_local() or not self.cheat_on("cheat_negocios_npc"):
            return
        market = self._business_market()
        for actor in market["actors"].values():
            if actor.get("dead"):
                continue
            for ident in list(actor.get("businesses", [])):
                l = self.lugares.get(ident)
                if l is None or market["business_owners"].get(ident) != actor["id"] or ident in self.j.propiedades:
                    continue
                self._business_npc_settle(actor, l)
                self._business_npc_manage(actor, l, self._business_npc_state(actor, l))

    def npc_business_step(self, dt):
        if not self.business_finance_local() or not self.cheat_on("cheat_negocios_npc"):
            return
        from .vehicle_market import register_actor
        self._npc_business_delay = getattr(self, "_npc_business_delay", 0.0) + max(0.0, float(dt))
        if self._npc_business_delay < 10.0:
            return
        self._npc_business_delay %= 10.0
        # Register actual live NPCs through the shared bounded vehicle-market pool.
        for person in self.personas:
            if not person.muerto and getattr(person, "activo", True):
                register_actor(self, person=person)
        self.business_npc_daily()
        market = self._business_market()
        now = self.dia * 1440 + self.reloj
        for actor_id, actor in market["actors"].items():
            if actor.get("dead") or float(actor.get("busy_until", 0)) > now:
                continue
            for l in sorted(self.lugares.values(), key=lambda l: l.id):
                if l.tipo != "negocio" or l.mapa != actor.get("map") or l.id in actor.get("businesses", []):
                    continue
                if self.business_npc_buy(actor_id, l):
                    self.business_npc_offer(actor_id, l)
                    break
