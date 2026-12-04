from app.http.esquemas import (
    ErrorCampoDto,
    Esquema,
    Meta,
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
