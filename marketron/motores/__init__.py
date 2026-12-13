"""Registro dos 22 motores do Marketron."""
from __future__ import annotations

from .base import Motor
from .m01_radar import Radar
from .m02_concorrencia import Concorrencia
from .m03_estrategia import Estrategia
from .m04_redator import Redator
from .m05_designer import Designer
from .m06_videomaker import Videomaker
from .m07_social import Social
from .m08_agenda import Agenda
from .m09_publicador import Publicador
from .m10_seo import SEO
from .m11_publicidade import Publicidade
from .m12_email import Email
from .m13_crm import CRM
from .m14_funil import Funil
from .m15_lab_ab import LaboratorioAB
from .m16_estatistico import Estatistico
from .m17_otimizador import Otimizador
from .m18_fiscal import Fiscal
from .m19_vigilante import Vigilante
from .m20_vitrine import Vitrine
from .m21_github import GitHubMarketing
from .m22_orquestrador import Orquestrador

_MOTORES: list[Motor] = [
    Radar(), Concorrencia(), Estrategia(), Redator(), Designer(), Videomaker(),
    Social(), Agenda(), Publicador(), SEO(), Publicidade(), Email(), CRM(),
    Funil(), LaboratorioAB(), Estatistico(), Otimizador(), Fiscal(), Vigilante(),
    Vitrine(), GitHubMarketing(), Orquestrador(),
]

_POR_ID = {motor.identificador: motor for motor in _MOTORES}


def todos() -> list[Motor]:
    return list(_MOTORES)


def obter(identificador: str) -> Motor | None:
    return _POR_ID.get(identificador.upper())


def fichas() -> list[dict]:
    return [motor.ficha() for motor in _MOTORES]
