"""
Contrato de calidad de capas pesadas (DAT-13 / PERF-01). Se ejecuta sobre los archivos REALES del repositorio.
Las pruebas se omiten si el archivo no esta (p. ej. en un checkout parcial).
"""
import json
import math
import pytest
from conftest import RAIZ

pytestmark = pytest.mark.datos
shape = pytest.importorskip("shapely.geometry").shape

GEO = RAIZ / "datos" / "geo"
# subcarpeta de datos/geo/ donde vive cada capa vigilada
SUBCARPETA = {"Limite_municipal_opt.geojson": "limites/municipal", "Limites_Municipales.geojson": "limites/municipal",
              "region_Norte.geojson": "limites/ageb", "region_Occidente.geojson": "limites/ageb", "region_Centro.geojson": "limites/ageb",
              "Region_nacional_2026.geojson": "limites/nacional"}
# presupuesto de peso (MB) por capa que descarga el navegador; evita regresiones de PERF-01
PRESUPUESTO_MB = {"Limite_municipal_opt.geojson": 12, "region_Norte.geojson": 25, "region_Occidente.geojson": 20,
                  "region_Centro.geojson": 25, "Limites_Municipales.geojson": 32, "Region_nacional_2026.geojson": 20}


def cargar(nombre):
    p = GEO / SUBCARPETA[nombre] / nombre
    if not p.exists():
        pytest.skip(f"{nombre} no esta en el checkout")
    return p, json.loads(p.read_text(encoding="utf-8"))["features"]


@pytest.mark.parametrize("nombre", sorted(PRESUPUESTO_MB))
def test_capa_sin_geometrias_invalidas_y_dentro_de_presupuesto(nombre):
    p, feats = cargar(nombre)
    invalidas = [f["properties"].get("cve_umun") or f["properties"].get("CVEGEO") for f in feats
                 if f.get("geometry") and not shape(f["geometry"]).is_valid]
    assert not invalidas, f"{len(invalidas)} geometrias invalidas, p. ej. {invalidas[:5]}"
    assert p.stat().st_size / 1e6 <= PRESUPUESTO_MB[nombre], f"{nombre} supera el presupuesto de {PRESUPUESTO_MB[nombre]} MB"


def test_limite_municipal_opt_no_esta_colapsado():
    _, feats = cargar("Limite_municipal_opt.geojson")
    ids = [f["properties"]["cve_umun"] for f in feats]
    assert len(ids) == len(set(ids)) == 1060, "un feature por municipio (1,054 originales + 6 agregados el 2026-12-09)"
    nuevos = {"02006": "San Quintín", "02007": "San Felipe", "17034": "Coatetelco", "17035": "Xoxocotla",
              "17036": "Hueyapan", "24059": "Villa de Pozos"}
    por_id = {f["properties"]["cve_umun"]: f["properties"] for f in feats}
    for k, nombre in nuevos.items():
        assert por_id[k]["nom_mun"] == nombre and por_id[k]["NOMGEO"], f"municipio agregado {k} sin nombre de entidad"
    for f in feats:
        assert set(f["properties"]) == {"cve_ent", "nom_mun", "cve_umun", "CVEGEO", "NOMGEO"}
        assert f["properties"]["cve_ent"] == f["properties"]["cve_umun"][:2] == f["properties"]["CVEGEO"]
    tlalpan = next(f for f in feats if f["properties"]["cve_umun"] == "09012")
    g = shape(tlalpan["geometry"])
    km2 = g.area * 111.0 * 111.0 * math.cos(math.radians(g.centroid.y))
    assert 280 < km2 < 340, f"Tlalpan mide {km2:.0f} km2 (debe rondar 310): geometria colapsada"
    assert min(shape(f["geometry"]).area for f in feats) > 0, "hay municipios con area cero"
