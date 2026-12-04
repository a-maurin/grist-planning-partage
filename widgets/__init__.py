# -*- coding: utf-8 -*-
"""Package widgets : formules HTML pérennes et interactives du planning partagé."""

from widgets.formule_semainier import FORMULE_SEMAINIER_HTML
from widgets.formule_infobulles import (
    FORMULE_PLANNING_COLLECTIF,
    FORMULE_SEMAINIER_HTML as FORMULE_SEMAINIER_INFOBULLES,
    FORMULE_SITUATION_JOUR_HTML,
)
from widgets.formule_planning_html import (
    FORMULE_PLANNING_HTML_LOT2,
    FORMULE_PLANNING_HTML,
)
from widgets.formule_synthese_html import FORMULE_SYNTHESE_HTML
from widgets.ma_synthese_html import generer_widget_ma_synthese
from widgets.formulaire_html import (
    CUSTOM_WIDGET_BUILDER_URL,
    construire_options_custom_widget,
    generer_widget_formulaire_demande,
    generer_widget_formulaire_evenement,
)

__all__ = [
    "FORMULE_SEMAINIER_HTML",
    "FORMULE_PLANNING_COLLECTIF",
    "FORMULE_SITUATION_JOUR_HTML",
    "FORMULE_PLANNING_HTML_LOT2",
    "FORMULE_PLANNING_HTML",
    "FORMULE_SYNTHESE_HTML",
    "generer_widget_ma_synthese",
    "CUSTOM_WIDGET_BUILDER_URL",
    "construire_options_custom_widget",
    "generer_widget_formulaire_demande",
    "generer_widget_formulaire_evenement",
]
