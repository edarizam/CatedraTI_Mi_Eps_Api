import sys


def test_version_de_python():
    assert sys.version_info[:2] >= (3, 12)


def test_dependencias_instaladas():
    import fastapi  # noqa: F401
    import httpx  # noqa: F401
    import pydantic
    import pydantic_settings  # noqa: F401
    import uvicorn  # noqa: F401

    version = tuple(int(x) for x in pydantic.VERSION.split(".")[:2])
    assert version >= (2, 11)


def test_dependencias_del_agente():
    import langchain_core  # noqa: F401
    import langchain_google_genai  # noqa: F401
