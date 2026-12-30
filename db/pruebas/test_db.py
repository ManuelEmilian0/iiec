"""
Pruebas del esquema de base de datos (PostgreSQL 16 / PostGIS 3). Levantan un cluster temporal, aplican las migraciones, cargan los datos reales
del repositorio y verifican (1) que las reglas RECHAZAN datos malos y (2) los contratos de datos que el visor y el modelo esperan.

  pytest db/pruebas -q            (se omiten si no hay binarios de PostgreSQL)
Variables: IIEC_DATA_REPO=ruta1:ruta2 raices adicionales donde buscar archivos de datos.
"""
import glob
import os
import pathlib
import shutil
import subprocess
import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]
RAICES = [str(REPO)] + [r for r in os.environ.get("IIEC_DATA_REPO", "").split(":") if r]
BIN = sorted(glob.glob("/usr/lib/postgresql/*/bin"))
pytestmark = pytest.mark.skipif(not BIN and not os.environ.get("IIEC_PSQL"), reason="PostgreSQL no instalado")
EXTERNO = os.environ.get("IIEC_PSQL")                      # base ya existente (CI con servicio PostGIS)
SIN_POSTGIS = (os.environ.get("IIEC_POSTGIS") != "1") and not glob.glob("/usr/share/postgresql/*/extension/postgis.control")
BASE = EXTERNO.split() if EXTERNO else ["psql", "-h", "/tmp/pgprueba_sock", "-U", "postgres", "-d", "iiec_prueba"]
PSQL = BASE + ["-X", "-q", "-At", "-v", "ON_ERROR_STOP=1"]
PUNTO = (lambda lon, lat: f"ROW({lon},{lat})::public.geometry") if SIN_POSTGIS else (lambda lon, lat: f"ST_SetSRID(ST_MakePoint({lon},{lat}),4326)")

def sh(cmd, **kw):
    env = dict(os.environ, SIN_POSTGIS="1" if SIN_POSTGIS else "0")
    return subprocess.run(cmd, capture_output=True, text=True, env=env, **kw)

def q(sql):
    r = sh(PSQL + ["-c", sql])
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()

def falla(sql, fragmento):
    """La sentencia debe ser rechazada por la base, y por la regla esperada."""
    r = sh(PSQL + ["-c", sql])
    assert r.returncode != 0, f"La base ACEPTO un dato invalido: {sql[:90]}"
    assert fragmento.lower() in r.stderr.lower(), f"Se rechazo, pero por otra razon: {r.stderr.strip()[:300]}"

@pytest.fixture(scope="module", autouse=True)
def base():
    r = sh(["bash", str(REPO / "tools/db/reconstruir_prueba.sh"), *RAICES])
    assert r.returncode == 0, r.stdout[-800:] + r.stderr[-1500:]
    yield
    if not EXTERNO:
        sh(["bash", str(REPO / "tools/db/cluster_prueba.sh"), "fin"])

# estructura
def test_inventario_de_objetos():
    assert int(q("select count(*) from pg_class c join pg_namespace n on n.oid=c.relnamespace where relkind='r' and nspname in ('geo','cat','emp','oem','red','doc','meta','app')")) == 40
    assert int(q("select count(*) from pg_constraint c join pg_namespace n on n.oid=c.connamespace where contype='f' and nspname in ('geo','cat','emp','oem','red','doc','meta','app')")) >= 50
    # toda tabla tiene llave primaria y comentario
    assert q("select count(*) from pg_class c join pg_namespace n on n.oid=c.relnamespace where relkind='r' and nspname in ('geo','cat','emp','oem','red','doc','meta','app') and not exists (select 1 from pg_constraint k where k.conrelid=c.oid and k.contype='p')") == "0"
    sin_coment = q("select string_agg(nspname||'.'||relname, ', ') from pg_class c join pg_namespace n on n.oid=c.relnamespace where relkind='r' and nspname in ('geo','cat','emp','oem','red','doc','meta','app') and obj_description(c.oid) is null")
    assert sin_coment in ("", None), f"tablas sin COMMENT (el diccionario de datos las dejaria vacias): {sin_coment}"

def test_migraciones_registradas_e_inmutables(tmp_path):
    assert q("select count(*) from meta.migracion") == "11"
    d = tmp_path / "mig"
    shutil.copytree(REPO / "db/migraciones", d)
    f = d / "V003__geo.sql"
    f.write_text(f.read_text(encoding="utf-8") + "\n-- alterada\n", encoding="utf-8")
    r = sh(["python3", str(REPO / "tools/db/aplicar_migraciones.py"), "--psql", " ".join(BASE), "--dir", str(d)] + (["--sin-postgis"] if SIN_POSTGIS else []))
    assert r.returncode != 0 and "inmutables" in (r.stderr + r.stdout)

# las reglas rechazan datos malos
@pytest.mark.parametrize("sql,frag", [
    ("insert into emp.unidad_economica(id_ue,nombre,origen) values (0,'x','FDM')", "unidad_economica_id_ue_check"),
    ("insert into emp.unidad_economica(id_ue,nombre,origen,clee) values (900001,'x','FDM','CLEE-INVALIDA')", "clee_check"),
    ("insert into emp.unidad_economica(id_ue,nombre,origen) values (900002,'x','DENUE_ENRIQUECIDO')", "unidad_economica_check"),
    ("insert into emp.unidad_economica(id_ue,nombre,origen,cvegeo_mun) values (900003,'x','FDM','99999')", "foreign key"),
    ("update emp.ue_tier set es_principal = true where tier_id = 9 and id_ue in (select id_ue from emp.ue_tier limit 1) and false; insert into emp.ue_tier(id_ue,tier_id,es_principal) values (1,3,true)", "ue_tier"),
    ("insert into red.enlace_inferido(id_corrida,id_proveedor,id_comprador,tier_proveedor,tier_comprador,distancia_km,flujo_estimado,confiabilidad_nodal) values (1,1,2,1,1,1,1,'alta')", "enlace_inferido_check"),
    ("insert into red.enlace_inferido(id_corrida,id_proveedor,id_comprador,tier_proveedor,tier_comprador,distancia_km,flujo_estimado,confiabilidad_nodal) values (1,5,5,2,1,1,1,'alta')", "enlace_inferido_check"),
    ("insert into red.enlace_inferido(id_corrida,id_proveedor,id_comprador,tier_proveedor,tier_comprador,distancia_km,flujo_estimado,confiabilidad_nodal) values (1,1,2,2,1,1,0,'alta')", "flujo_estimado_check"),
    ("insert into red.corrida_modelo(nombre,estado) values ('x','reproducible')", "corrida_modelo_check"),
    ("insert into oem.oem_planta(id_ue,marca) values (1,'Sin marca automotriz registrada: la unidad «X» figura en el archivo original')", "marca_check"),
    ("insert into doc.fuente_documental(cita_apa7,tipo,fecha_consulta) values ('Cita de prueba suficientemente larga','base',current_date); insert into oem.inversion(id_ue,tipo,concepto,monto,ambito,id_fuente) select (select min(id_ue) from oem.oem_planta),'PRIVADA','c',100,'a',max(id_fuente) from doc.fuente_documental", "inversion_check"),
    ("insert into app.usuario(email,rol,hash_pw) values ('a@b.mx','admin','contrasena-en-claro')", "hash_pw_check"),
    ("insert into doc.fuente_documental(cita_apa7,tipo,fecha_consulta,sha256) values ('Cita de prueba suficientemente larga','base',current_date,'xyz')", "sha256_check"),
])
def test_la_base_rechaza_datos_invalidos(sql, frag):
    r = sh(PSQL + ["-c", sql])
    assert r.returncode != 0, f"La base ACEPTO un dato invalido: {sql[:100]}"
    assert any(f.lower() in r.stderr.lower() for f in frag.split("|")), f"Rechazo por otra razon: {r.stderr.strip()[:300]}"

def test_geometria_fuera_de_mexico_se_rechaza():
    falla(f"insert into emp.unidad_economica(id_ue,nombre,origen,geom) values (900010,'x','FDM',{PUNTO(-106418003,31.7)})", "geom")
    falla(f"insert into emp.unidad_economica(id_ue,nombre,origen,geom) values (900011,'x','FDM',{PUNTO(-10.5,31.7)})", "geom")

def test_un_solo_poligono_confirmado_por_planta():
    fid = q("select fid_poligono from oem.poligono_planta where fid_poligono not in (select fid_poligono from oem.planta_poligono) limit 1")
    ue = q("select id_ue from oem.planta_poligono where estado_enlace='CONFIRMADO' limit 1")
    falla(f"insert into oem.planta_poligono(id_ue,fid_poligono,metodo,estado_enlace) values ({ue},{fid},'MANUAL','CONFIRMADO')", "planta_poligono_un_confirmado")

def test_bitacora_es_solo_anexar():
    q("insert into app.bitacora(accion) values ('prueba')")
    falla("update app.bitacora set accion='alterada'", "append-only")
    falla("delete from app.bitacora", "append-only")

def test_api_no_lee_rfc():
    falla("set role iiec_api; select rfc from emp.evidencia_registro", "permission denied")

# contratos con los datos reales
def test_datos_reales_cargados():
    assert q("select count(*) from geo.municipio") == "2478"
    assert q("select count(*) from emp.unidad_economica where origen='DENUE_ENRIQUECIDO'") == "1990"
    assert q("select count(*) from oem.oem_planta") == "60"
    assert q("select count(*) from oem.poligono_planta") == "25"
    assert q("select count(*) from red.enlace_inferido") == "95368"
    assert q("select count(*) from emp.ue_correccion") == "4"

def test_dat03_las_4_longitudes_corregidas_y_209_aristas_marcadas():
    assert q("select count(*) from emp.unidad_economica where coord_corregida") == "4"
    assert q("select count(*) from red.v_enlace_distancia_inconsistente") == "209"   # corrida legada hecha con la longitud erronea

def test_dat08_ninguna_marca_es_texto_narrativo():
    assert q("select count(*) from oem.oem_planta where length(marca) > 40 or marca ~ '[«»:]'") == "0"
    assert int(q("select count(*) from oem.oem_planta where marca_nota is not null")) >= 2   # lo narrativo vive aparte

def test_dat09_identidad_verificada_por_una_persona_queda_trazada():
    """VinFast (427) y JAC / Giant Motors (716) se verificaron el 2026-12-09: el nivel cambia, la alerta original se conserva."""
    filas = q("select id_ue||'|'||alerta_identidad_nivel||'|'||(alerta_identidad is not null)||'|'||coalesce(verificado_por,'')||'|'||verificado_en "
              "from oem.oem_planta where id_ue in (427,716) order by id_ue").splitlines()
    assert filas == ["427|VERIFICADO_HUMANO|true|Responsable del proyecto (IIEc-UNAM)|2026-12-09",
                     "716|VERIFICADO_HUMANO|true|Responsable del proyecto (IIEc-UNAM)|2026-12-09"]
    assert q("select count(*) from oem.oem_planta where alerta_identidad_nivel='REVISAR_NOMBRE'") == "0"

def test_verificado_humano_exige_responsable_fecha_y_fuente():
    falla("update oem.oem_planta set alerta_identidad_nivel='VERIFICADO_HUMANO', verificado_por=null where id_ue=427", "oem_planta_verificacion_completa")
    falla("update oem.oem_planta set alerta_identidad_nivel='NIVEL_INVENTADO' where id_ue=427", "oem_planta_alerta_identidad_nivel_check")

def test_decisiones_sobre_cruces_planta_poligono_quedan_registradas():
    ids = q("select string_agg(id_ue::text, ',' order by id_ue) from oem.planta_poligono where revisado_por is not null and estado_enlace='CONFIRMADO'")
    assert ids == "1862,1864,1997"                       # decididos el 2026-12-09; el metodo original se conserva
    assert q("select count(*) from oem.planta_poligono where revisado_por is not null and decision_nota is null") == "0"

def test_decision_de_cruce_exige_responsable():
    falla("update oem.planta_poligono set decision_nota='x', revisado_por=null, revisado_en=null where id_ue=1862", "planta_poligono_decision_con_responsable")

def test_directorio_es_consistente():
    for vista in ("emp.v_ue_nivel_inconsistente", "emp.v_ue_sin_tier_principal", "doc.v_fuentes_no_publicables"):
        assert q(f"select count(*) from {vista}") == "0", vista
    assert q("select count(*) from oem.v_planta_poligono_pendiente") == "1"      # solo Honda (id 1999, poligono 11) sigue en revision

def test_toda_ue_del_directorio_tiene_clave_y_ubicacion_completas():
    # la unica carencia permitida del directorio es la CLEE (el CSV enriquecido no la trae): hallazgo DAT-14
    assert q("select count(*) from emp.v_ue_incompletas where origen='DENUE_ENRIQUECIDO' and faltantes <> 'sin clee'") == "0"

def test_renombrar_nivel_institucional_es_un_solo_update():
    """DAT-04 (decision pendiente): NUCLEO_CONFIRMADO -> NUCLEO_REGISTRAL se resuelve con un UPDATE del catalogo, sin tocar 1,092 filas a mano."""
    sql = ("begin; update cat.nivel_institucional set codigo='NUCLEO_REGISTRAL' where codigo='NUCLEO_CONFIRMADO'; "
           "select count(*) from emp.unidad_economica where nivel_inst_parcial='NUCLEO_REGISTRAL'; rollback;")
    r = subprocess.run(PSQL, input=sql, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "1092" in r.stdout
