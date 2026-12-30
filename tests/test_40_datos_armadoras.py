import csv
import json
import pytest
from conftest import RAIZ

pytestmark = pytest.mark.datos
GJ = json.loads((RAIZ / "datos" / "geo" / "empresas" / "armadoras_poligonos.geojson").read_text(encoding="utf-8"))
FEATS = GJ["features"]
ESTADOS_ENLACE = {"CONFIRMADO", "CONFIRMADO_ESPACIAL", "PROBABLE_REVISAR", "SIN_POLIGONO"}


def test_contrato_basico():
    assert GJ["type"] == "FeatureCollection" and len(FEATS) == 25
    fids = [f["properties"]["fid_poligono"] for f in FEATS]
    assert sorted(fids) == list(range(1, 26)), "fid_poligono debe ser 1..25 sin huecos ni repetidos"
    for f in FEATS:
        p = f["properties"]
        assert len(p["cve_ent"]) == 2 and p["cve_ent"].isdigit()
        assert p["area_ha"] > 0 and p["fecha_sat"][:2] == "20"
        assert f["geometry"]["type"] == "MultiPolygon"


def test_geometrias_validas_y_en_mexico():
    pytest.importorskip("shapely")
    from shapely.geometry import shape
    for f in FEATS:
        g = shape(f["geometry"])
        assert g.is_valid and not g.is_empty
        minx, miny, maxx, maxy = g.bounds
        assert minx > -118 and maxx < -86 and miny > 14 and maxy < 33


def test_area_declarada_vs_calculada_dentro_de_tolerancia():
    for f in FEATS:
        p = f["properties"]
        assert abs(p["area_ha"] / p["area_ha_calc"] - 1) < 0.03, p["fid_poligono"]


def test_cruce_con_base_armadoras_consistente():
    with open(RAIZ / "datos" / "tablas" / "armadoras" / "armadoras_enlace_poligonos.csv", encoding="utf-8", newline="") as fh:
        filas = list(csv.DictReader(fh))
    assert len({r["id_ue"] for r in filas}) == len(filas), "id_ue duplicado en el cruce"
    fids = {f["properties"]["fid_poligono"] for f in FEATS}
    for r in filas:
        assert r["estado_enlace"] in ESTADOS_ENLACE
        if r["estado_enlace"] != "SIN_POLIGONO":
            assert int(r["fid_poligono"]) in fids
        else:
            assert r["fid_poligono"] == ""
    ids_en_geojson = {i.strip() for f in FEATS for i in (f["properties"].get("ids_ue") or "").split(";") if i.strip()}
    ids_vinculados = {r["id_ue"] for r in filas if r["estado_enlace"] != "SIN_POLIGONO"}
    assert ids_en_geojson == ids_vinculados


def test_base_normalizada_conserva_anio_inicio_operaciones():
    """Regresion: el xlsx guarda el anio como flotante ('1992.0'); una version anulaba los 31 valores."""
    with open(RAIZ / "datos" / "tablas" / "armadoras" / "armadoras_base_normalizada.csv", encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    anios = [r["inicio_operaciones"] for r in filas if r["inicio_operaciones"]]
    assert len(anios) >= 30, f"se esperaban >= 30 anios y hay {len(anios)}"
    assert all(a.isdigit() and 1900 <= int(a) <= 2100 for a in anios), "anio no entero o fuera de 1900-2100"


def test_verificaciones_humanas_tienen_responsable_fecha_y_fuente():
    with open(RAIZ / "datos" / "tablas" / "armadoras" / "armadoras_base_normalizada.csv", encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    verificadas = [r for r in filas if r["alerta_identidad_nivel"] == "VERIFICADO_HUMANO"]
    assert {r["id_ue"] for r in verificadas} == {"427", "716"}
    for r in verificadas:
        assert r["verificado_por"] and r["verificado_en"] and "Fuente:" in r["verificacion_nota"], r["id_ue"]
    assert not [r["id_ue"] for r in filas if r["alerta_identidad_nivel"].startswith("REVISAR")], "toda alerta REVISAR_* debe estar verificada"


def test_decisiones_de_cruce_se_reflejan_en_el_enlace_y_en_los_poligonos():
    with open(RAIZ / "datos" / "tablas" / "armadoras" / "armadoras_enlace_poligonos.csv", encoding="utf-8", newline="") as f:
        enlace = list(csv.DictReader(f))
    with open(RAIZ / "datos" / "tablas" / "armadoras" / "armadoras_decisiones_enlace.csv", encoding="utf-8", newline="") as f:
        decisiones = list(csv.DictReader(f))
    por_id = {r["id_ue"]: r for r in enlace}
    for d in decisiones:
        fila = por_id[d["id_ue"]]
        assert fila["estado_enlace"] == d["estado_nuevo"] and fila["decidido_por"] == d["decidido_por"], d["id_ue"]
    for ft in FEATS:                    # enlace_estado de cada poligono = estados distintos y ordenados de sus unidades vinculadas
        fid = ft["properties"]["fid_poligono"]
        estados = sorted({r["estado_enlace"] for r in enlace if r["fid_poligono"] and int(float(r["fid_poligono"])) == fid})
        assert ft["properties"]["enlace_estado"] == ("; ".join(estados) or "SIN_UE_VINCULADA"), fid
