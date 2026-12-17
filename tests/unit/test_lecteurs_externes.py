# -*- coding: utf-8 -*-
"""Tests unitaires Lot 5 : accès lecture seule externe limité au planning partagé."""

import ast
import datetime
import json
import os
import shutil
import subprocess
import types
import pytest

import configurer_droits_planning as cdp
import configurer_vues_agents as cva
import creer_planning_partage as cpp
from tests.unit.test_deploiement_et_formules import _MockGristServer
from widgets.formule_aide_legende import FORMULE_AIDE_LEGENDE_HTML
from widgets.formule_infobulles import FORMULE_PLANNING_DIRECTION
from widgets.planning_interactif_html import generer_widget_planning_interactif


ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _trouver_navigateur_headless():
    """Localise Chromium/Chrome/Edge headless sur Linux ou Windows."""
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    return None


class _EmptyRec:
    def __getattr__(self, _name):
        return None


def _eval_acl_formula(formula, user, rec=None, new_rec=None):
    """Évalue une formule ACL Grist de façon déterministe dans un contexte contrôlé."""
    if not formula:
        return True
    env = {
        "OWNER": "owners",
        "EDITOR": "editors",
        "VIEWER": "viewers",
        "user": user,
        "rec": rec or _EmptyRec(),
        "newRec": new_rec or _EmptyRec(),
    }
    return bool(eval(formula, {"__builtins__": {}}, env))


def _resolve_table_permission(regles, res_map, table_id, col_ids, user, rec=None):
    """Résout les bits R/U/C/D à la manière de Grist (première règle fixant chaque bit par rulePos croissant)."""
    res_id = res_map[(table_id, col_ids)]
    matching = sorted(
        (rg for rg in regles if rg.get("resource") == res_id and not rg.get("userAttributes")),
        key=lambda rg: rg.get("rulePos", 0),
    )
    bits = {}
    for rg in matching:
        if not _eval_acl_formula(rg.get("aclFormula", ""), user, rec=rec):
            continue
        ptxt = rg.get("permissionsText", "")
        i = 0
        while i + 1 < len(ptxt):
            sign, bit = ptxt[i], ptxt[i + 1]
            if sign in ("+", "-") and bit in ("R", "U", "C", "D") and bit not in bits:
                bits[bit] = sign
            i += 2
    return "".join(f"{bits[b]}{b}" for b in ("R", "U", "C", "D") if b in bits)


def test_neutralite_stricte_lot5():
    """Vérifie l'absence de mention de direction régionale ou de courriel réel dans les fichiers du Lot 5."""
    fichiers = [
        "creer_planning_partage.py",
        "configurer_vues_agents.py",
        "configurer_droits_planning.py",
        "widgets/formule_infobulles.py",
        "widgets/planning_interactif_html.py",
    ]
    for rel in fichiers:
        with open(os.path.join(ROOT_DIR, rel), "r", encoding="utf-8") as fh:
            contenu = fh.read().lower()
        assert "direction régionale" not in contenu, f"Mention non neutre trouvée dans {rel}"
        assert "direction regionale" not in contenu, f"Mention non neutre trouvée dans {rel}"
        assert "virginie.pucelle" not in contenu
        assert "hadrien.mauriac" not in contenu

    widget = generer_widget_planning_interactif()
    assert "Lecture seule (Lecteur externe)" in widget["_js"]
    assert "Direction régionale" not in widget["_js"]
    assert "Est_Gestionnaire" not in cdp.EST_GESTIONNAIRE
    assert "Est_Encadrant" in cdp.EST_GESTIONNAIRE


def test_matrice_acl_lecteur_externe_fail_closed():
    """Vérifie la matrice ACL complète pour OWNER, encadrant, agent actif, lecteur externe actif/inactif et tiers."""
    res_map = {
        (r["tableId"], r["colIds"]): idx + 1
        for idx, r in enumerate(cdp.RESSOURCES_ACL)
    }
    regles = cdp.construire_regles_acl(res_map, annee=2027)

    # Attribut utilisateur user.LecteurExterne à rulePos = 0.2
    regle_attr = next(
        (rg for rg in regles if rg.get("rulePos") == 0.2 and rg.get("userAttributes")),
        None,
    )
    assert regle_attr is not None
    attr_cfg = json.loads(regle_attr["userAttributes"])
    assert attr_cfg == {
        "name": "LecteurExterne",
        "tableId": "Lecteurs_Externes",
        "lookupColId": "Email",
        "charId": "Email",
    }

    # Ordre rulePos : règles par colonne Planning_HTML avant la règle table Planning_HTML:*
    pos_dir = max(rg["rulePos"] for rg in regles if rg["resource"] == res_map[("Planning_HTML", "Html_Direction")])
    pos_int = max(rg["rulePos"] for rg in regles if rg["resource"] == res_map[("Planning_HTML", "Html,Referentiel_UI_JSON")])
    pos_tbl = min(rg["rulePos"] for rg in regles if rg["resource"] == res_map[("Planning_HTML", "*")])
    assert pos_dir < pos_int < pos_tbl

    # Aucune formule ne doit réintroduire Est_Gestionnaire
    for rg in regles:
        assert "Est_Gestionnaire" not in rg.get("aclFormula", "")

    u_owner = types.SimpleNamespace(Access="owners", Email="owner@example.org", Agent=None, LecteurExterne=None)
    u_enc = types.SimpleNamespace(
        Access="editors", Email="enc@example.org",
        Agent=types.SimpleNamespace(Actif=True, Est_Encadrant=True, Nom="Encadrant Test", Code="ENC", Validation_Conges_Active=True),
        LecteurExterne=None,
    )
    u_agent = types.SimpleNamespace(
        Access="editors", Email="agent@example.org",
        Agent=types.SimpleNamespace(Actif=True, Est_Encadrant=False, Nom="Agent Test", Code="AGT", Validation_Conges_Active=True),
        LecteurExterne=None,
    )
    u_ext_actif = types.SimpleNamespace(
        Access="viewers", Email="lecteur@example.org",
        Agent=None,
        LecteurExterne=types.SimpleNamespace(Actif=True, Email="lecteur@example.org"),
    )
    u_ext_inactif = types.SimpleNamespace(
        Access="viewers", Email="inactif@example.org",
        Agent=None,
        LecteurExterne=types.SimpleNamespace(Actif=False, Email="inactif@example.org"),
    )
    u_tiers = types.SimpleNamespace(Access="viewers", Email="tiers@example.org", Agent=None, LecteurExterne=None)

    # Planning_HTML.Html_Direction
    assert _resolve_table_permission(regles, res_map, "Planning_HTML", "Html_Direction", u_owner) == "+R+U+C+D"
    assert _resolve_table_permission(regles, res_map, "Planning_HTML", "Html_Direction", u_enc) == "+R+U+C+D"
    assert _resolve_table_permission(regles, res_map, "Planning_HTML", "Html_Direction", u_agent) == "+R-U-C-D"
    assert _resolve_table_permission(regles, res_map, "Planning_HTML", "Html_Direction", u_ext_actif) == "+R-U-C-D"
    assert _resolve_table_permission(regles, res_map, "Planning_HTML", "Html_Direction", u_ext_inactif) == "-R-U-C-D"
    assert _resolve_table_permission(regles, res_map, "Planning_HTML", "Html_Direction", u_tiers) == "-R-U-C-D"

    # Planning_HTML (Html, Referentiel_UI_JSON)
    assert _resolve_table_permission(regles, res_map, "Planning_HTML", "Html,Referentiel_UI_JSON", u_owner) == "+R+U+C+D"
    assert _resolve_table_permission(regles, res_map, "Planning_HTML", "Html,Referentiel_UI_JSON", u_enc) == "+R+U+C+D"
    assert _resolve_table_permission(regles, res_map, "Planning_HTML", "Html,Referentiel_UI_JSON", u_agent) == "+R-U-C-D"
    assert _resolve_table_permission(regles, res_map, "Planning_HTML", "Html,Referentiel_UI_JSON", u_ext_actif) == "-R-U-C-D"
    assert _resolve_table_permission(regles, res_map, "Planning_HTML", "Html,Referentiel_UI_JSON", u_ext_inactif) == "-R-U-C-D"

    # Lecteurs_Externes
    assert _resolve_table_permission(regles, res_map, "Lecteurs_Externes", "*", u_owner) == "+R+U+C+D"
    assert _resolve_table_permission(regles, res_map, "Lecteurs_Externes", "*", u_enc) == "+R+U+C+D"
    assert _resolve_table_permission(regles, res_map, "Lecteurs_Externes", "*", u_agent) == "-R-U-C-D"
    assert _resolve_table_permission(regles, res_map, "Lecteurs_Externes", "*", u_ext_actif) == "-R-U-C-D"

    # Vues_Agents_HTML
    assert _resolve_table_permission(regles, res_map, "Vues_Agents_HTML", "*", u_owner) == "+R+U+C+D"
    assert _resolve_table_permission(regles, res_map, "Vues_Agents_HTML", "*", u_enc) == "+R+U+C+D"
    assert _resolve_table_permission(regles, res_map, "Vues_Agents_HTML", "*", u_agent) == "+R-U-C-D"
    assert _resolve_table_permission(regles, res_map, "Vues_Agents_HTML", "*", u_ext_actif) == "-R-U-C-D"
    assert _resolve_table_permission(regles, res_map, "Vues_Agents_HTML", "*", u_ext_inactif) == "-R-U-C-D"

    # Toutes les autres tables : -R-U-C-D pour LecteurExterne actif
    for tbl in (
        "Planning", "Synthese", "Demandes_Periodes", "Permanences_PAP",
        "Acces_Gestionnaires", "Agents", "Evenements_Collectifs",
        "Types_Evenements", "Parametres", "Parametres_Synthese",
        "Referentiel_Codes", "Jours_Feries", "Vacances_Scolaires",
    ):
        assert _resolve_table_permission(regles, res_map, tbl, "*", u_ext_actif) == "-R-U-C-D", (
            f"LecteurExterne actif ne doit avoir aucun accès sur {tbl}"
        )

    # Delta /access : viewers pour lecteurs externes actifs uniquement, sans écraser les internes
    delta = cdp.construire_delta_acces_document(
        agents_records=[{"fields": {"Email": "agent@example.org", "Actif": True}}],
        owner_email="owner@example.org",
        lecteurs_externes_records=[
            {"fields": {"Email": "lecteur@example.org", "Actif": True}},
            {"fields": {"Email": "inactif@example.org", "Actif": False}},
            {"fields": {"Email": "agent@example.org", "Actif": True}},
        ],
    )
    assert delta["users"]["everyone@getgrist.com"] is None
    assert delta["users"]["owner@example.org"] == "owners"
    assert delta["users"]["agent@example.org"] == "editors"
    assert delta["users"]["lecteur@example.org"] == "viewers"
    assert "inactif@example.org" not in delta["users"]


def test_formule_html_direction_anonymisation_pap_et_ast():
    """Vérifie AST, anonymisation ABS/1/2 ABS, TT/1/2 TT, Repos/JF/RH, PAP, effectifs et absence de commentaires."""
    # 1. Garde-fous AST : syntaxe valide, pas de variable rec, imports explicites, pas de 2027 en dur
    assert "2027" not in FORMULE_PLANNING_DIRECTION
    assert "Demandes_Periodes" not in FORMULE_PLANNING_DIRECTION
    fn_src = "def _f():\n" + "\n".join("    " + ln for ln in FORMULE_PLANNING_DIRECTION.splitlines())
    tree = ast.parse(fn_src)
    assigned_names = {
        node.id for node in ast.walk(tree)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)
    }
    assert "rec" not in assigned_names

    # 2. Exécution dans un bac à sable simulant les tables Grist
    class _TableSim:
        def __init__(self, rows):
            self.all = list(rows)

        def lookupRecords(self, **kwargs):
            res = list(self.all)
            for k, v in kwargs.items():
                if k == "sort_by":
                    res.sort(key=lambda x: getattr(x, v, 0))
                else:
                    res = [x for x in res if getattr(x, k, None) == v]
            return res

    agents_sim = [
        types.SimpleNamespace(Code="ENC1", Nom="Alice Martin", Brigade="Nord", Ordre_Affichage=1, Actif=True, Est_Encadrant=True),
        types.SimpleNamespace(Code="AGT1", Nom="Bruno Durand", Brigade="Sud", Ordre_Affichage=2, Actif=True, Est_Encadrant=False),
        types.SimpleNamespace(Code="AGT2", Nom="Claire Petit", Brigade="Nord", Ordre_Affichage=3, Actif=True, Est_Encadrant=False),
        types.SimpleNamespace(Code="AGT3", Nom="David Leroy", Brigade="Sud", Ordre_Affichage=4, Actif=True, Est_Encadrant=False),
    ]
    d1 = datetime.date(2028, 3, 6)
    d2 = datetime.date(2028, 3, 7)
    d3 = datetime.date(2028, 3, 8)
    planning_sim = [
        types.SimpleNamespace(
            Date=d1, Jour="Lundi", Est_Ferie=False,
            Effectifs_Presents=2, Alerte_effectifs="",
            Etat_Agents=json.dumps({
                "ENC1": ["MO", "MO"],
                "AGT1": ["1/2 ASA", "TT_FLOT"],
                "AGT2": ["CM", "CM"],
                "AGT3": ["", ""],
            }),
            Agents_PAP=json.dumps(["AGT3"]),
        ),
        types.SimpleNamespace(
            Date=d2, Jour="Mardi", Est_Ferie=False,
            Effectifs_Presents=1, Alerte_effectifs="Effectif faible",
            Etat_Agents=json.dumps({
                "ENC1": ["CPAT", "CPAT"],
                "AGT1": ["ADOP", "ADOP"],
                "AGT2": ["1/2 MO", "1/2 TT_FLOT"],
                "AGT3": ["RH", "Repos"],
            }),
            Agents_PAP=json.dumps([]),
        ),
        types.SimpleNamespace(
            Date=d3, Jour="Mercredi", Est_Ferie=True,
            Effectifs_Presents=0, Alerte_effectifs="",
            Etat_Agents=json.dumps({
                "ENC1": ["JF", "JF"],
                "AGT1": ["ASA", "ASA"],
                "AGT2": ["CA", "CA"],
                "AGT3": ["JF", "JF"],
            }),
            Agents_PAP=json.dumps([]),
        ),
    ]
    type_ev = types.SimpleNamespace(id=1, Nom="Réunion", Couleur="Bleu", Compte_Absent=False)
    events_sim = [
        types.SimpleNamespace(
            id=1, Type_Evenement=type_ev, Intitule="Point hebdo",
            Creneau="Matin uniquement", Date_Debut=d1, Date_Fin=d1,
            Tout_Le_Service=True, Agents_Concernes=[],
        )
    ]
    ref_codes_sim = [
        types.SimpleNamespace(Code=c, Compte_Absent=True)
        for c in ("MO", "CM", "CPAT", "ADOP", "ASA", "CA", "RH", "Repos", "JF")
    ]

    ns = {
        "Agents": _TableSim(agents_sim),
        "Planning": _TableSim(planning_sim),
        "Evenements_Collectifs": _TableSim(events_sim),
        "Vacances_Scolaires": _TableSim([]),
        "Referentiel_Codes": _TableSim(ref_codes_sim),
        "Types_Evenements": _TableSim([type_ev]),
        "Permanences_PAP": _TableSim([]),
        "TODAY": lambda: d1,
    }
    exec(compile(tree, "<Html_Direction>", "exec"), ns)
    html_out = ns["_f"]()

    # Anonymisation stricte des motifs confidentiels
    for code_interdit in (">MO<", ">1/2 MO<", ">CM<", ">CPAT<", ">ADOP<", ">ASA<", ">1/2 ASA<"):
        assert code_interdit not in html_out, f"Motif confidentiel non anonymisé : {code_interdit}"
    assert ">ABS<" in html_out
    assert ">1/2 ABS<" in html_out

    # Conservation des codes autorisés, TT/1/2 TT, PAP, Effectifs et Opérations
    assert ">TT<" in html_out
    assert ">1/2 TT<" in html_out
    assert ">RH<" in html_out
    assert ">Repos<" in html_out
    assert ">JF<" in html_out
    assert ">CA<" in html_out
    assert "cell-pap" in html_out
    assert ">PAP<" in html_out
    assert "Point hebdo [M]" in html_out
    assert "Encadrants :" in html_out
    assert "Agents :" in html_out
    assert "En attente" not in html_out


def test_migration_vues_agents_html_sans_doublon_ni_champ_orphelin(monkeypatch):
    """Vérifie la migration idempotente vers Vues_Agents_HTML sans doublon et avec préservation GPL v3."""
    server = _MockGristServer("DOC_MIG_LOT5")
    monkeypatch.setattr("requests.get", server.get)
    monkeypatch.setattr("requests.post", server.post)
    monkeypatch.setattr("requests.patch", server.patch)

    # Simuler un document pré-Lot 5 (sans Lecteurs_Externes ni Vues_Agents_HTML)
    cpp.creer_tables_si_absentes("https://grist.exemple.fr/api", {}, "DOC_MIG_LOT5")
    server.tables.pop("Lecteurs_Externes", None)
    server.tables.pop("Vues_Agents_HTML", None)
    # Retirer Html_Direction de Planning_HTML pour tester sa création REST
    server.tables["Planning_HTML"]["cols"].pop("Html_Direction", None)
    server.tables["Planning_HTML"]["col_fields"].pop("Html_Direction", None)

    t_ph_id = server.tables["Planning_HTML"]["id"]
    # Pré-créer une vue "📍 Situation du jour" pointant encore sur Planning_HTML avec un champ orphelin
    v_sit_old = cva.assurer_vue_et_page("https://grist.exemple.fr/api", {}, "DOC_MIG_LOT5", cva.VUE_SITUATION, 1.0, 0)
    s_sit_old = cva.assurer_section("https://grist.exemple.fr/api", {}, "DOC_MIG_LOT5", v_sit_old, t_ph_id, "custom", cva.VUE_SITUATION)
    old_col_ref = server.tables["Planning_HTML"]["cols"]["Html"]
    server.meta["_grist_Views_section_field"].append({
        "id": 999,
        "fields": {"parentId": s_sit_old, "colRef": old_col_ref, "parentPos": 1.0},
    })

    # Passe 1 : migration
    res1 = cva.configurer_vues_agents(api_url="https://grist.exemple.fr/api", headers={}, doc_id="DOC_MIG_LOT5", annee=2027)
    assert "Lecteurs_Externes" in server.tables
    assert len(server.tables["Lecteurs_Externes"]["records"]) == 0
    assert "Vues_Agents_HTML" in server.tables
    assert len(server.tables["Vues_Agents_HTML"]["records"]) == 1
    assert "Html_Direction" in server.tables["Planning_HTML"]["cols"]

    t_va_id = server.tables["Vues_Agents_HTML"]["id"]
    sec_sit = next(s for s in server.meta["_grist_Views_section"] if s["id"] == res1[cva.VUE_SITUATION]["section_ids"][0])
    sec_aide = next(s for s in server.meta["_grist_Views_section"] if s["id"] == res1[cva.VUE_AIDE]["section_ids"][0])
    sec_plan = next(s for s in server.meta["_grist_Views_section"] if s["id"] == res1[cva.VUE_PLANNING]["section_ids"][0])

    assert sec_sit["fields"]["tableRef"] == t_va_id
    assert sec_aide["fields"]["tableRef"] == t_va_id
    assert sec_plan["fields"]["tableRef"] == t_ph_id

    # Le champ orphelin pointant sur Planning_HTML a été nettoyé
    assert not any(f["id"] == 999 for f in server.meta["_grist_Views_section_field"])

    # Planning_HTML ne porte plus que "📅 Planning partagé"
    sections_ph = [s for s in server.meta["_grist_Views_section"] if s["fields"].get("tableRef") == t_ph_id]
    assert len(sections_ph) == 1
    assert sections_ph[0]["fields"]["title"] == cva.VUE_PLANNING

    # Attribution GPL v3 préservée dans FORMULE_AIDE_LEGENDE_HTML
    assert "GPL" in FORMULE_AIDE_LEGENDE_HTML

    # Passe 2 : idempotence stricte (zéro doublon)
    nb_views = len(server.meta["_grist_Views"])
    nb_secs = len(server.meta["_grist_Views_section"])
    cva.configurer_vues_agents(api_url="https://grist.exemple.fr/api", headers={}, doc_id="DOC_MIG_LOT5", annee=2027)
    assert len(server.meta["_grist_Views"]) == nb_views
    assert len(server.meta["_grist_Views_section"]) == nb_secs
    assert len(server.tables["Vues_Agents_HTML"]["records"]) == 1
    assert len(server.tables["Lecteurs_Externes"]["records"]) == 0


def test_widget_planning_mode_lecteur_externe_dom_headless(tmp_path):
    """Vérifie dans Chromium headless le mode Lecture seule (Lecteur externe) avec replis silencieux."""
    browser = _trouver_navigateur_headless()
    if not browser:
        pytest.skip("Navigateur Chromium/Chrome headless introuvable.")

    widget = generer_widget_planning_interactif()
    html_dir = (
        '<div class="planning-wrap"><div class="planning-scroll">'
        '<table class="planning-table"><thead><tr>'
        '<th class="col-date">Date</th><th class="col-eff">Effectif</th><th class="col-ops">Opérations</th>'
        '<th class="col-agent" data-brigade="Nord" data-agent="Alice Martin">Alice<br>Martin</th>'
        '</tr></thead><tbody>'
        '<tr class="row-work" data-date="2028-03-06">'
        '<td class="col-date">Lun. 06/03</td>'
        '<td class="col-eff"><span class="badge-ok">1</span></td>'
        '<td class="col-ops" data-ops="1" data-date="2028-03-06">-</td>'
        '<td class="col-agent cell-pap" data-brigade="Nord" data-date="2028-03-06" data-agent="Alice Martin" data-pap="1">'
        '<div class="pap-tag">PAP</div><span class="b bf bi bc-abs">ABS</span></td>'
        '</tr></tbody></table></div></div>'
    )
    html_dir_js = json.dumps(html_dir)
    harness = f"""
<script>
window.__jsErrors = [];
window.addEventListener("error", (e) => window.__jsErrors.push(String(e.message || e)));
window.addEventListener("unhandledrejection", (e) => window.__jsErrors.push(String(e.reason || e)));
window.grist = {{
  ready: () => {{}},
  onRecords: () => {{}},
  docApi: {{
    fetchTable: async (tbl) => {{
      if (tbl === "Planning_HTML") {{
        return {{
          id: [1],
          Html: [["C"]],
          Referentiel_UI_JSON: [["C"]],
          Html_Direction: [{html_dir_js}],
        }};
      }}
      throw new Error("Access denied on " + tbl);
    }},
    applyUserActions: async () => {{ throw new Error("Write forbidden"); }},
  }},
}};
</script>
"""
    page = widget["_html"].replace("</head>", harness + "</head>")
    page = page.replace("</body>", f"<script>{widget['_js']}</script></body>")
    check_js = """
<script>
setTimeout(() => {
  const badge = document.getElementById("userContextBadge");
  const btnDrawer = document.getElementById("btnOpenDrawer");
  const drawer = document.getElementById("saisieDrawer");
  const cell = document.querySelector("td.col-agent[data-agent]");
  const ops = document.querySelector("td.col-ops[data-ops]");
  if (cell) cell.click();
  if (ops) ops.click();
  const out = {
    errors: window.__jsErrors,
    badgeText: badge ? badge.textContent.trim() : "",
    badgeReadonly: badge ? badge.classList.contains("is-readonly") : false,
    drawerBtnHidden: btnDrawer ? btnDrawer.classList.contains("hidden") : false,
    drawerOpen: drawer ? drawer.classList.contains("open") : false,
    editableCells: document.querySelectorAll("td.cell-editable").length,
    opsEditable: document.querySelectorAll("td.cell-ops-editable").length,
    pendingBadges: document.querySelectorAll(".pi-pending-wrap").length,
    hasAbs: document.body.textContent.includes("ABS"),
    hasPap: document.body.textContent.includes("PAP"),
  };
  const pre = document.createElement("pre");
  pre.id = "TEST_RESULT_JSON";
  pre.textContent = JSON.stringify(out);
  document.body.appendChild(pre);
}, 350);
</script>
"""
    page = page.replace("</body>", check_js + "</body>")
    html_file = tmp_path / "lecteur_externe.html"
    html_file.write_text(page, encoding="utf-8")

    cmd = [
        browser, "--headless=new", "--disable-gpu", "--no-sandbox",
        "--virtual-time-budget=2000", "--dump-dom", html_file.as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    assert res.returncode == 0, res.stderr[-400:]
    marker = 'id="TEST_RESULT_JSON">'
    assert marker in res.stdout
    raw_json = res.stdout.split(marker, 1)[1].split("</pre>", 1)[0]
    data = json.loads(raw_json)
    assert data["errors"] == []
    assert data["badgeText"] == "Lecture seule (Lecteur externe)"
    assert data["badgeReadonly"] is True
    assert data["drawerBtnHidden"] is True
    assert data["drawerOpen"] is False
    assert data["editableCells"] == 0
    assert data["opsEditable"] == 0
    assert data["pendingBadges"] == 0
    assert data["hasAbs"] is True
    assert data["hasPap"] is True
