#!/usr/bin/env python3
"""
Normaliza la Base de Armadoras (Nacional_Armadoras_INEGI-IIEc.xlsx) para carga a base de datos (DAT-08 / DAT-09).

- Campos clave con TIPO estricto: id_ue/fid int, cvegeo_mun str(5), scian str(6), clee str(28), inicio_operaciones int.
- Texto narrativo dentro de campos clave (p. ej. MARCA="Sin marca automotriz registrada: ...", CLEE="Sin registro: ...")
  se MUEVE a una columna <campo>_nota y el campo clave queda nulo. No se pierde informacion ni se inventa ninguna.
- «TEXTO» entre comillas angulares dentro de MARCA se conserva aparte como nombre_unidad_narrativa (no es marca).
- CLEE verificada contra el extracto INEGI (INEGI_DENUE_14092026.xlsx): si la CLEE existe pero pertenece a OTRA unidad
  (nombre distinto de la marca declarada) se emite alerta_identidad (caso VinFast / COMPAS, id_ue 427).
Uso: python3 tools/etl/normalizar_base_armadoras.py Nacional_Armadoras_INEGI-IIEc.xlsx datos/tablas/empresas/INEGI_DENUE_14092026.xlsx
        --salida datos/tablas/armadoras/armadoras_base_normalizada.csv --hallazgos datos/calidad/DAT-08_hallazgos_base_armadoras.csv [--enlace datos/tablas/armadoras/armadoras_enlace_poligonos.csv] [--verificaciones datos/tablas/armadoras/armadoras_verificaciones.csv]
"""
import argparse
import re

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("armadoras")
ap.add_argument("inegi")
ap.add_argument("--salida", required=True)
ap.add_argument("--hallazgos", required=True)
ap.add_argument("--enlace")
ap.add_argument("--verificaciones")
a = ap.parse_args()
# verificaciones humanas de identidad (datos/tablas/armadoras/armadoras_verificaciones.csv): una alerta REVISAR_* con decision registrada pasa a VERIFICADO_HUMANO; el dato no se modifica
verif, verificados = {}, set()
if a.verificaciones:
    tabla = pd.read_csv(a.verificaciones, dtype=str)
    faltantes = {"id_ue", "campo", "resultado", "verificado_por", "verificado_en", "nota", "fuente"} - set(tabla.columns)
    if faltantes:
        raise SystemExit(f"{a.verificaciones}: faltan columnas {sorted(faltantes)}")
    tabla = tabla[tabla.campo == "identidad_clee"]
    if tabla.id_ue.duplicated().any() or (tabla.resultado != "VERIFICADO_HUMANO").any():
        raise SystemExit(f"{a.verificaciones}: id_ue repetido o resultado distinto de VERIFICADO_HUMANO")
    verif = {int(r.id_ue): r for r in tabla.itertuples()}

x = pd.ExcelFile(a.armadoras)
ll = x.parse("FDM_LLAVES", dtype=str)
ev = x.parse("FDM_EVALUACION_URBANA", dtype={"CVEGEO": str, "CLEE": str, "SCIAN": str})
at = x.parse("FDM_ATRIBUTOS", dtype=str)
inegi = pd.read_excel(a.inegi, sheet_name="INEGI_DENUE_14092026", dtype=str)
clee_inegi = dict(zip(inegi["Clee"], inegi["Nombre de la Unidad Económica"]))
clee_razon = dict(zip(inegi["Clee"], inegi["Razón social"]))
# Municipio segun el PROPIO extracto INEGI (no segun el prefijo de la CLEE: en el extracto el prefijo y la clave de municipio difieren en algunos registros, p. ej. Audi y VW en Puebla)
clee_cve = {c: f"{int(e):02d}{int(m):03d}" for c, e, m in zip(inegi["Clee"], inegi["Clave entidad"], inegi["Clave municipio"])}
clee_prefijo_difiere = {c for c, k in clee_cve.items() if c[:5] != k}
# Abreviaturas de uso corriente de una marca en nombres de unidades; editar aqui si aparecen otras (no se infiere nada fuera de esta lista).
ALIAS = {"VOLKSWAGEN": ["VW"], "GENERAL MOTORS": ["GM"]}
REVISAR = ("REVISAR_GEO", "REVISAR_NOMBRE")      # niveles de alerta que exigen una verificacion humana registrada
BANDERA_OEM = {"SÍ": True, "NO": False}

for d, c in ((ll, "id_ue"), (ll, "fid_armadoras"), (ll, "fid_pdf"), (at, "id_ue")):
    d[c] = d[c].astype(int)
base = ll.merge(ev.add_prefix("ev_"), left_on="fid_armadoras", right_on="ev_FID_ARMADORAS", how="left") \
         .merge(at[["id_ue", "marca_original", "nombre_asentamiento"]], on="id_ue", how="left")

hall = []
def nota(id_ue, campo, valor, problema, accion):
    hall.append(dict(id_ue=id_ue, campo=campo, valor_original=str(valor)[:140], problema=problema, accion=accion))

def texto(v):
    return None if (v is None or (isinstance(v, float) and pd.isna(v))) else str(v).strip()

filas = []
for _, r in base.iterrows():
    i = r.id_ue
    o = dict(id_ue=i, fid_armadoras=r.fid_armadoras, fid_pdf=r.fid_pdf if r.fid_pdf != 0 else None)
    if r.fid_pdf == 0:
        nota(i, "fid_pdf", 0, "0 usado como 'sin PDF' (centinela en un campo llave)", "se deja nulo")
    # --- marca
    marca = texto(r.ev_MARCA)
    nota_marca = None
    unidad = None
    if marca and len(marca) > 25:
        m = re.search(r"«([^»]+)»", marca)
        unidad = m.group(1) if m else None
        nota_marca, marca = marca, None
        nota(i, "MARCA", nota_marca, "texto narrativo en campo clave", "movido a marca_nota; marca = nulo" + (f"; nombre_unidad_narrativa='{unidad}'" if unidad else ""))
    if marca is None:
        mo = texto(r.marca_original)
        if mo and mo.upper() != "ND" and ":" not in mo:
            marca = mo
            nota(i, "MARCA", nota_marca or "(vacio)", "marca ausente en FDM_EVALUACION_URBANA", f"tomada de FDM_ATRIBUTOS.marca_original='{mo}'")
    o.update(marca=marca, marca_nota=nota_marca, nombre_unidad_narrativa=unidad, marca_original_atributos=texto(r.marca_original))
    # --- asentamiento
    asent = texto(r.ev_ASENTAMIENTO)
    na = None
    if asent and asent.lower().startswith("sin asentamiento"):
        na, asent = asent, None
        nota(i, "ASENTAMIENTO", na, "texto narrativo en campo clave", "movido a asentamiento_nota")
    o.update(asentamiento=asent, asentamiento_nota=na, nombre_asentamiento=texto(r.nombre_asentamiento))
    # --- instalacion y banderas con dominio cerrado
    en_oem = texto(r.ev_EN_OEM_PLANTA)
    o.update(tipo_instalacion=texto(r.ev_TIPO_INSTALACION), en_oem_planta_original=en_oem,
             en_oem_planta=BANDERA_OEM.get(en_oem),
             en_oem_planta_por_confirmar=bool(en_oem and "CONFIRMAR" in en_oem.upper()))
    # --- geografia
    cve = texto(r.ev_CVEGEO)
    o.update(entidad=texto(r.ev_ENTIDAD), municipio=texto(r.ev_MUNICIPIO), cvegeo_mun=cve.zfill(5) if cve else None,
             localidad=texto(r.ev_LOCALIDAD), lat=r.ev_LATITUD, lon=r.ev_LONGITUD)
    # --- CLEE y SCIAN
    clee = texto(r.ev_CLEE) or texto(r.clee)
    nc = None
    if clee and not re.fullmatch(r"[0-9]{11}[0-9A-Z]{17}", clee):
        nc, clee = clee, None
        nota(i, "CLEE", nc, "texto narrativo en campo clave (no es una CLEE de 28 caracteres)", "movido a clee_nota; clee = nulo")
    scian = texto(r.ev_SCIAN) or texto(r.scian_clee)
    ns = None
    if scian and not re.fullmatch(r"[0-9]{6}", scian):
        ns, scian = scian, None
        nota(i, "SCIAN", ns, "texto narrativo en campo clave", "movido a scian_nota; scian = nulo")
    o.update(clee=clee, clee_nota=nc, scian=scian, scian_nota=ns)
    # --- verificacion de identidad de la CLEE contra el extracto INEGI (3 pruebas objetivas, sin inferir nada)
    #   P1 geografia: la clave ent+mun del registro INEGI de esa CLEE debe igualar cvegeo_mun declarado (si no hay geografia declarada, P1 no aplica)
    #   P2 nombre: la marca (o un alias abreviado) aparece en el nombre de la unidad o en la razon social de INEGI
    #   P3 existencia: la CLEE existe en el extracto
    alerta = nivel = n_inegi = rs_inegi = geo_ok = None
    o["clee_en_extracto_inegi"] = None
    if clee:
        n_inegi = texto(clee_inegi.get(clee)) if clee in clee_inegi else None
        rs_inegi = texto(clee_razon.get(clee))
        o["clee_en_extracto_inegi"] = n_inegi is not None
        geo_ok = (clee_cve.get(clee) == cve.zfill(5)) if (cve and clee in clee_cve) else None
        if n_inegi is not None:
            texto_inegi = f"{n_inegi or ''} {rs_inegi or ''}".upper()
            fichas = [marca.upper()] + ALIAS.get(marca.upper(), []) if marca else []
            nombre_ok = any(re.search(rf"(?<![A-Z0-9]){re.escape(t)}(?![A-Z0-9])", texto_inegi) for t in fichas)
            if geo_ok is False:
                nivel = "REVISAR_GEO"
                alerta = f"El extracto INEGI ubica la CLEE en el municipio {clee_cve[clee]}, la base declara {cve}"
            elif not marca:
                nivel = "SIN_MARCA"
            elif not nombre_ok:
                nivel = "REVISAR_NOMBRE"
                alerta = f"Marca declarada '{marca}' no aparece en el nombre INEGI '{n_inegi}' ni en la razon social '{rs_inegi}' (misma CLEE, mismo municipio)"
            else:
                nivel = "COHERENTE"
        else:
            nivel = "CLEE_NO_ENCONTRADA"
        if nivel in REVISAR:
            vv = verif.get(int(i))
            if vv is None:
                nota(i, "CLEE/MARCA", f"{clee} / {marca}", f"identidad por verificar ({nivel})", alerta + " (DAT-09: requiere verificacion humana; no se modifica el dato)")
            else:
                verificados.add(int(i))
                nota_ver = f"{vv.nota} Fuente: {vv.fuente}"
                o.update(verificacion_nota=nota_ver, verificado_por=vv.verificado_por, verificado_en=vv.verificado_en)
                alerta = f"{alerta} | VERIFICADO el {vv.verificado_en}: {nota_ver}"
                nivel = "VERIFICADO_HUMANO"
    o.update(clee_prefijo_difiere_de_clave_mun=(clee in clee_prefijo_difiere) if clee else None, clee_nombre_inegi=n_inegi, clee_razon_social_inegi=rs_inegi,
             clee_municipio_coincide=geo_ok, alerta_identidad_nivel=nivel, alerta_identidad=alerta)
    ini = texto(r.ev_INICIO_OPERACIONES)
    # el xlsx guarda el anio como flotante ("1992.0"): se acepta 4 digitos con parte decimal cero; todo lo demas es texto narrativo
    m_ini = re.fullmatch(r"(\d{4})(?:\.0+)?", ini) if ini else None
    o["inicio_operaciones"] = int(m_ini.group(1)) if m_ini and 1900 <= int(m_ini.group(1)) <= 2100 else None
    if ini and o["inicio_operaciones"] is None:
        nota(i, "INICIO_OPERACIONES", ini, "valor no interpretable como anio (1900-2100)", "valor nulo")
    o["pais_origen"] = texto(r.pais_origen)
    filas.append(o)

out = pd.DataFrame(filas)
out["inicio_operaciones"] = pd.to_numeric(out["inicio_operaciones"]).astype("Int64")  # entero con nulos: sin ".0" al escribir el CSV
if a.enlace:
    en = pd.read_csv(a.enlace, dtype={"id_ue": int, "cvegeo_mun": str})[["id_ue", "fid_poligono", "estado_enlace"]]
    out = out.merge(en.rename(columns={"fid_poligono": "id_poligono", "estado_enlace": "poligono_estado_enlace"}), on="id_ue", how="left")
    out["id_poligono"] = out["id_poligono"].astype("Int64")
if set(verif) - verificados:
    raise SystemExit(f"verificaciones sin alerta de identidad que resolver: {sorted(set(verif) - verificados)}")
VER = ["verificacion_nota", "verificado_por", "verificado_en"]
for c in VER:
    if c not in out:
        out[c] = None
out = out[[c for c in out.columns if c not in VER] + VER]
out.to_csv(a.salida, index=False, encoding="utf-8")
pd.DataFrame(hall).to_csv(a.hallazgos, index=False, encoding="utf-8")
print(f"{len(out)} plantas | hallazgos {len(hall)}: " + str(pd.DataFrame(hall).groupby('campo').size().to_dict()))
print("identidad CLEE (niveles):", out.alerta_identidad_nivel.value_counts(dropna=False).to_dict())
print("por revisar:", out.loc[out.alerta_identidad_nivel.isin(REVISAR), ["id_ue", "marca", "alerta_identidad_nivel"]].values.tolist())
