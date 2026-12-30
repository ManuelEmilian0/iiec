"""
Herramientas ETL de decisiones humanas y de ampliacion de Limite_municipal_opt.
Usan fixtures sinteticos en tmp_path: no leen ni modifican los datos reales del repositorio.
"""
import csv
import json
import subprocess
import sys

import pytest
from conftest import RAIZ

pytestmark = pytest.mark.datos
ETL = RAIZ / "tools" / "etl"


def ejecutar(script, *args):
    return subprocess.run([sys.executable, "-I", str(ETL / script), *map(str, args)], capture_output=True, text=True, check=False)


def escribir_csv(ruta, filas):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(filas)


def leer_csv(ruta):
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# aplicar_decisiones_enlace.py
def poligono_gdal(fid, estado):
    return ('{ "type": "Feature", "properties": { "fid_poligono": %d, "marca": "X", "enlace_estado": "%s", "fuente_geometria": "f.gpkg" }, '
            '"geometry": null }' % (fid, estado))


def geojson_gdal(*features):
    return '{\n"type": "FeatureCollection",\n"name": "p",\n"features": [\n' + ",\n".join(features) + "\n]\n}\n"


@pytest.fixture
def raiz_enlace(tmp_path):
    escribir_csv(tmp_path / "datos" / "tablas" / "armadoras" / "armadoras_enlace_poligonos.csv", [
        {"id_ue": "1", "fid_poligono": "10", "estado_enlace": "PROBABLE_REVISAR"},
        {"id_ue": "2", "fid_poligono": "10", "estado_enlace": "CONFIRMADO"},
        {"id_ue": "3", "fid_poligono": "20", "estado_enlace": "PROBABLE_REVISAR"},
        {"id_ue": "4", "fid_poligono": "", "estado_enlace": "SIN_POLIGONO"}])
    escribir_csv(tmp_path / "datos" / "tablas" / "armadoras" / "armadoras_decisiones_enlace.csv", [
        {"id_ue": "1", "fid_poligono": "10", "estado_nuevo": "CONFIRMADO", "decidido_por": "Responsable", "decidido_en": "2026-12-09", "nota": "marca y distancia"}])
    empresas = tmp_path / "datos" / "geo" / "empresas"
    (empresas / "armadoras_poligonos").mkdir(parents=True)
    (empresas / "armadoras_poligonos.geojson").write_text(
        geojson_gdal(poligono_gdal(10, "CONFIRMADO; PROBABLE_REVISAR"), poligono_gdal(20, "PROBABLE_REVISAR")), encoding="utf-8")
    (empresas / "armadoras_poligonos" / "poligono_10.geojson").write_text(
        geojson_gdal(poligono_gdal(10, "CONFIRMADO; PROBABLE_REVISAR")), encoding="utf-8")
    return tmp_path


def test_decision_actualiza_enlace_y_solo_el_poligono_decidido(raiz_enlace):
    r = ejecutar("aplicar_decisiones_enlace.py", "--raiz", raiz_enlace)
    assert r.returncode == 0, r.stderr
    filas = {f["id_ue"]: f for f in leer_csv(raiz_enlace / "datos" / "tablas" / "armadoras" / "armadoras_enlace_poligonos.csv")}
    assert filas["1"]["estado_enlace"] == "CONFIRMADO" and filas["1"]["decidido_por"] == "Responsable"
    assert filas["1"]["decidido_en"] == "2026-12-09" and filas["1"]["decision_nota"] == "marca y distancia"
    assert filas["3"]["estado_enlace"] == "PROBABLE_REVISAR" and filas["3"]["decidido_por"] == ""
    maestro = (raiz_enlace / "datos" / "geo" / "empresas" / "armadoras_poligonos.geojson").read_text(encoding="utf-8")
    assert maestro == geojson_gdal(poligono_gdal(10, "CONFIRMADO"), poligono_gdal(20, "PROBABLE_REVISAR")), "solo cambia enlace_estado del poligono 10"
    assert '"enlace_estado": "CONFIRMADO"' in (raiz_enlace / "datos" / "geo" / "empresas" / "armadoras_poligonos" / "poligono_10.geojson").read_text(encoding="utf-8")


def test_decision_es_idempotente(raiz_enlace):
    assert ejecutar("aplicar_decisiones_enlace.py", "--raiz", raiz_enlace).returncode == 0
    antes = {p: p.read_bytes() for p in raiz_enlace.rglob("*") if p.is_file()}
    r = ejecutar("aplicar_decisiones_enlace.py", "--raiz", raiz_enlace)
    assert r.returncode == 0 and "0 poligonos" in r.stdout
    assert {p: p.read_bytes() for p in raiz_enlace.rglob("*") if p.is_file()} == antes


def test_decision_se_detiene_si_cambiaria_un_poligono_no_mencionado(raiz_enlace):
    maestro = raiz_enlace / "datos" / "geo" / "empresas" / "armadoras_poligonos.geojson"
    maestro.write_text(geojson_gdal(poligono_gdal(10, "CONFIRMADO; PROBABLE_REVISAR"), poligono_gdal(20, "CONFIRMADO")), encoding="utf-8")
    antes = {p: p.read_bytes() for p in raiz_enlace.rglob("*") if p.is_file()}
    r = ejecutar("aplicar_decisiones_enlace.py", "--raiz", raiz_enlace)
    assert r.returncode != 0 and "sin que una decision lo mencione" in r.stderr
    assert {p: p.read_bytes() for p in raiz_enlace.rglob("*") if p.is_file()} == antes, "no debe escribir nada al fallar"


@pytest.mark.parametrize("cambio,mensaje", [
    ({"fid_poligono": "99"}, "no con 99"),
    ({"estado_nuevo": "INVENTADO"}, "estado_nuevo invalido"),
    ({"id_ue": "77"}, "no esta en el enlace"),
])
def test_decision_invalida_se_rechaza(raiz_enlace, cambio, mensaje):
    ruta = raiz_enlace / "datos" / "tablas" / "armadoras" / "armadoras_decisiones_enlace.csv"
    fila = {**leer_csv(ruta)[0], **cambio}
    escribir_csv(ruta, [fila])
    r = ejecutar("aplicar_decisiones_enlace.py", "--raiz", raiz_enlace)
    assert r.returncode != 0 and mensaje in r.stderr


# reconstruir_limite_municipal_opt.py --agregar
def cuadro(x):
    return {"type": "MultiPolygon", "coordinates": [[[[x, 20.0], [x + 1, 20.0], [x + 1, 21.0], [x, 21.0], [x, 20.0]]]]}


@pytest.fixture
def capas_opt(tmp_path):
    pytest.importorskip("shapely")
    fuente = [{"type": "Feature", "properties": {"CVEGEO": f"01{n:03d}", "NOMMUN": f"Municipio {n}", "NOM_ENT": None if n == 4 else "Aguascalientes"},
               "geometry": cuadro(-102.0 + n)} for n in range(1, 5)]
    actual = [{"type": "Feature", "properties": {"cve_ent": "01", "nom_mun": f"Municipio {n}", "cve_umun": f"01{n:03d}", "CVEGEO": "01", "NOMGEO": "Aguascalientes"},
               "geometry": cuadro(-50.0 + n)} for n in range(1, 4)]          # geometria arbitraria: debe conservarse tal cual
    (tmp_path / "fuente.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": fuente}), encoding="utf-8")
    (tmp_path / "opt.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": actual}), encoding="utf-8")
    with open(tmp_path / "bitacora.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerows([["cve_umun", "nom_mun", "area_fuente_km2", "cambio_area_pct", "puntos"], *[[f"01{n:03d}", f"Municipio {n}", "100.0", "0.0", "5"] for n in range(1, 4)]])
    return tmp_path


def reconstruir(carpeta, *extra):
    return ejecutar("reconstruir_limite_municipal_opt.py", carpeta / "fuente.geojson", carpeta / "opt.geojson", carpeta / "salida.geojson",
                    "--bitacora", carpeta / "bitacora.csv", *extra)


def test_agregar_conserva_lo_existente_y_completa_el_nombre_de_entidad(capas_opt):
    antes = json.loads((capas_opt / "opt.geojson").read_text(encoding="utf-8"))["features"]
    bit_antes = (capas_opt / "bitacora.csv").read_text(encoding="utf-8").splitlines()
    r = reconstruir(capas_opt, "--agregar", "01004")
    assert r.returncode == 0, r.stderr
    despues = json.loads((capas_opt / "salida.geojson").read_text(encoding="utf-8"))["features"]
    assert [f["properties"]["cve_umun"] for f in despues] == ["01001", "01002", "01003", "01004"]
    assert despues[:3] == antes, "las geometrias y propiedades existentes no cambian"
    assert despues[3]["properties"] == {"cve_ent": "01", "nom_mun": "Municipio 4", "cve_umun": "01004", "CVEGEO": "01", "NOMGEO": "Aguascalientes"}
    assert despues[3]["geometry"]["type"] == "MultiPolygon"
    bit = (capas_opt / "bitacora.csv").read_text(encoding="utf-8").splitlines()
    assert bit[:4] == bit_antes and len(bit) == 5 and bit[4].startswith("01004,Municipio 4,")


@pytest.mark.parametrize("ids,mensaje", [("01002", "ya estan en opt_actual"), ("99999", "faltan en la fuente")])
def test_agregar_rechaza_ids_repetidos_o_inexistentes(capas_opt, ids, mensaje):
    r = reconstruir(capas_opt, "--agregar", ids)
    assert r.returncode != 0 and mensaje in r.stderr
    assert not (capas_opt / "salida.geojson").exists()


def test_agregar_exige_la_bitacora_existente(capas_opt):
    (capas_opt / "bitacora.csv").unlink()
    r = reconstruir(capas_opt, "--agregar", "01004")
    assert r.returncode != 0 and "bitacora existente" in r.stderr
