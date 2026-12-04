from dataclasses import asdict

from fakes import RepositorioFalso

from app.application.panorama import ServicioPanorama
from app.http.esquemas import (
    ErrorCampoDto,
    Esquema,
    Meta,
    MetaPanorama,
    PanoramaDto,
    ProblemaDto,
    RespuestaSalud,
    SaludDto,
    _alias,
)


class EsquemaTasa(Esquema):
    tasa_10k: float
    datos_hasta: str


def test_alias_con_numeros():
    assert _alias("tasa_10k") == "tasa10k"
    assert _alias("datos_hasta") == "datosHasta"
    assert _alias("semestre_base") == "semestreBase"
    assert _alias("estado") == "estado"


def test_esquema_serializa_en_camel():
    dump = EsquemaTasa(tasa_10k=1.5, datos_hasta="2026-06").model_dump(by_alias=True)
    assert dump == {"tasa10k": 1.5, "datosHasta": "2026-06"}


def test_esquema_acepta_alias():
    assert EsquemaTasa.model_validate({"tasa10k": 1.5, "datosHasta": "x"}).tasa_10k == 1.5


def test_respuesta_salud_forma():
    respuesta = RespuestaSalud(
        data=SaludDto(estado="ok", version="2026-06"),
        meta=Meta(datos_hasta="2026-06"),
    )
    assert respuesta.model_dump(by_alias=True) == {
        "data": {"estado": "ok", "version": "2026-06"},
        "meta": {"datosHasta": "2026-06"},
    }


def test_problema_omite_errores_vacios():
    problema = ProblemaDto(title="No encontrado", status=404, detail="x", instance="/a")
    assert problema.model_dump(by_alias=True, exclude_none=True) == {
        "type": "about:blank",
        "title": "No encontrado",
        "status": 404,
        "detail": "x",
        "instance": "/a",
    }


def test_problema_con_errores():
    problema = ProblemaDto(
        title="Solicitud inválida",
        status=400,
        detail="x",
        instance="/a",
        errores=[ErrorCampoDto(campo="query.n", mensaje="m")],
    )
    dump = problema.model_dump(by_alias=True, exclude_none=True)
    assert dump["errores"] == [{"campo": "query.n", "mensaje": "m"}]


def test_panorama_dto_desde_servicio():
    p = ServicioPanorama(RepositorioFalso()).comparar(["savia"])
    d = PanoramaDto.model_validate(asdict(p)).model_dump(by_alias=True)
    assert set(d) == {
        "alcance",
        "titulo",
        "resumen",
        "semestre",
        "semestreBase",
        "semestresDisponibles",
        "indicadores",
        "ranking",
        "series",
        "motivos",
        "riesgo",
    }
    assert d["alcance"] == {"tipo": "comparacion", "eps": ["savia"]}
    assert set(d["indicadores"][1]) == {
        "serieId",
        "etiqueta",
        "valor",
        "texto",
        "reclamos",
        "reclamosTexto",
        "afiliados",
        "afiliadosTexto",
        "variacion",
    }
    assert d["indicadores"][0]["variacion"] == {
        "porcentaje": 0.0,
        "texto": "0,0 %",
        "tendencia": "estable",
    }
    assert set(d["ranking"][0]) == {
        "epsId",
        "nombre",
        "posicion",
        "valor",
        "texto",
        "variacion",
        "elegida",
    }
    assert set(d["series"][0]["puntos"][0]) == {"periodo", "etiqueta", "semestre", "valor", "texto"}
    assert set(d["motivos"][0]) == {"serieId", "etiqueta", "principales", "nota"}
    assert set(d["riesgo"][0]) == {"serieId", "etiqueta", "clasificaciones", "nota"}


def test_meta_panorama():
    meta = MetaPanorama(datos_hasta="2026-06", unidad="reclamos por cada 10.000 afiliados")
    assert meta.model_dump(by_alias=True) == {
        "datosHasta": "2026-06",
        "unidad": "reclamos por cada 10.000 afiliados",
    }
