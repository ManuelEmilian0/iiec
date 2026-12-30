"""
Infografias PDF de las plantas armadoras: catalogo, archivos y botones «Ver infografia» / «Descargar PDF» del visor.

- Sin navegador (marca `datos`): cada PDF esta en el catalogo y viceversa, tamano y sha256 coinciden, cada planta existe en la
  Base Nacional de Armadoras, el poligono del catalogo es el del GeoJSON, los grupos son opciones del filtro OEM, y las dos
  herramientas (indexar, optimizar) hacen lo que dicen.
- Con navegador (marca `e2e`): popup de un poligono, panel del filtro OEM y popup de un nodo OEM, con los PDF reales.
"""
import csv
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys

import pytest
from conftest import RAIZ, abrir_escala_municipal, iniciar_visor

CARPETA = RAIZ / "datos" / "documentos" / "infografias_armadoras"
INDICE = RAIZ / "datos" / "tablas" / "armadoras" / "infografias_indice.json"
CATALOGO = json.loads(INDICE.read_text(encoding="utf-8"))["infografias"]
POR_UE = {i["id_ue"]: i for i in CATALOGO}
def rotulo(i):
    """Como lo escribe el visor: el titulo del PDF y el ID de la planta (Nissan Aguascalientes tiene dos)."""
    return f"{i['titulo']} · ID {i['id_ue']}"


MARCADORES = re.compile(r"\b(undefined|NaN|N/?D|N/?A|null)\b")


def grupos_del_filtro():
    gj = json.loads((RAIZ / "datos/geo/red_proveeduria/red_proveeduria_enlaces_top5.geojson").read_text(encoding="utf-8"))
    return {f["properties"]["oem_grupo"] for f in gj["features"] if f["properties"].get("oem_grupo")}


# ---------------------------------------------------------------- datos

@pytest.mark.datos
def test_cada_pdf_esta_en_el_catalogo_y_viceversa():
    en_disco = {p.name for p in CARPETA.glob("*.pdf")}
    assert en_disco == {i["archivo"] for i in CATALOGO}
    assert len(CATALOGO) == len(POR_UE) == len(en_disco) == 31


@pytest.mark.datos
@pytest.mark.parametrize("i", CATALOGO, ids=lambda i: i["archivo"])
def test_tamano_huella_y_formato_de_cada_pdf(i):
    datos = (CARPETA / i["archivo"]).read_bytes()
    assert datos.startswith(b"%PDF-") and b"%%EOF" in datos[-1024:]
    assert len(datos) == i["bytes"]
    assert hashlib.sha256(datos).hexdigest() == i["sha256"]
    assert i["bytes"] < 2_000_000, "las infografias optimizadas pesan ~1 MB; un PDF mayor no paso por optimizar_infografias.py"
    assert re.fullmatch(rf".+_ID{i['id_ue']}\.pdf", i["archivo"])


@pytest.mark.datos
def test_cada_planta_existe_en_la_base_y_su_poligono_es_el_del_geojson():
    with (RAIZ / "datos/tablas/armadoras/armadoras_base_normalizada.csv").open(encoding="utf-8", newline="") as f:
        base = {int(r["id_ue"]): r for r in csv.DictReader(f)}
    gj = json.loads((RAIZ / "datos/geo/empresas/armadoras_poligonos.geojson").read_text(encoding="utf-8"))
    poligono_de = {int(u): f["properties"]["fid_poligono"] for f in gj["features"]
                   for u in re.split(r"[,; ]+", f["properties"]["ids_ue"] or "") if u}
    for ue, i in POR_UE.items():
        assert ue in base, ue
        assert i["fid_poligono"] == poligono_de.get(ue), (ue, i["fid_poligono"], poligono_de.get(ue))
        assert i["municipio"] == base[ue]["municipio"] and i["titulo"].strip()
    assert sum(1 for i in CATALOGO if i["fid_poligono"]) == 27


@pytest.mark.datos
def test_los_grupos_del_catalogo_son_opciones_del_filtro_oem():
    filtro = grupos_del_filtro()
    usados = {i["grupo_oem"] for i in CATALOGO if i["grupo_oem"]}
    assert usados <= filtro, usados - filtro
    assert filtro <= usados, f"opcion del filtro OEM sin ninguna infografia: {filtro - usados}"


@pytest.mark.datos
def test_el_indexador_regenera_el_catalogo_publicado(tmp_path):
    pytest.importorskip("pypdf")
    for rel in ("datos/tablas/armadoras/armadoras_base_normalizada.csv", "datos/geo/empresas/armadoras_poligonos.geojson"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_bytes((RAIZ / rel).read_bytes())
    destino = tmp_path / "datos/documentos/infografias_armadoras"
    destino.mkdir(parents=True)
    for p in CARPETA.glob("*.pdf"):
        os.symlink(p, destino / p.name)
    (tmp_path / "datos/tablas/armadoras").mkdir(parents=True, exist_ok=True)
    r = subprocess.run([sys.executable, "-I", str(RAIZ / "tools/etl/indexar_infografias.py"), "--raiz", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "datos/tablas/armadoras/infografias_indice.json").read_text(encoding="utf-8") == INDICE.read_text(encoding="utf-8")


@pytest.mark.datos
def test_el_indexador_se_detiene_si_el_nombre_o_la_planta_no_son_validos(tmp_path):
    pytest.importorskip("pypdf")
    for rel in ("datos/tablas/armadoras/armadoras_base_normalizada.csv", "datos/geo/empresas/armadoras_poligonos.geojson"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_bytes((RAIZ / rel).read_bytes())
    destino = tmp_path / "datos/documentos/infografias_armadoras"
    destino.mkdir(parents=True)
    modelo = (CARPETA / "Honda_ID1999.pdf").read_bytes()
    (destino / "Honda_sin_id.pdf").write_bytes(modelo)
    (destino / "Honda_ID999999.pdf").write_bytes(modelo)
    r = subprocess.run([sys.executable, "-I", str(RAIZ / "tools/etl/indexar_infografias.py"), "--raiz", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode != 0
    assert "<Marca>_ID<id_ue>.pdf" in r.stderr and "999999" in r.stderr
    assert not (tmp_path / "datos/tablas/armadoras/infografias_indice.json").exists()


@pytest.mark.datos
def test_el_optimizador_reduce_el_peso_y_conserva_paginas_y_texto(tmp_path):
    pikepdf = pytest.importorskip("pikepdf")
    pytest.importorskip("PIL")
    pypdf = pytest.importorskip("pypdf")
    spec = importlib.util.spec_from_file_location("optimizar_infografias", RAIZ / "tools/etl/optimizar_infografias.py")
    herramienta = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(herramienta)

    ruido = os.urandom(900 * 900 * 3)                                # ~2.4 MB que no comprime: supera el umbral de recompresion
    pdf = pikepdf.new()
    imagen = pikepdf.Stream(pdf, ruido)
    imagen.Type, imagen.Subtype, imagen.Width, imagen.Height = pikepdf.Name.XObject, pikepdf.Name.Image, 900, 900
    imagen.ColorSpace, imagen.BitsPerComponent = pikepdf.Name.DeviceRGB, 8
    fuente = pdf.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.Font, Subtype=pikepdf.Name.Type1, BaseFont=pikepdf.Name.Helvetica))
    pagina = pikepdf.Page(pdf.add_blank_page(page_size=(612, 792)))
    pagina.obj.Resources = pikepdf.Dictionary(XObject=pikepdf.Dictionary(Im0=imagen), Font=pikepdf.Dictionary(F1=fuente))
    pagina.obj.Contents = pdf.make_stream(b"q 400 0 0 400 50 300 cm /Im0 Do Q BT /F1 14 Tf 50 250 Td (Planta de prueba) Tj ET")
    origen, salida = tmp_path / "origen.pdf", tmp_path / "salida.pdf"
    pdf.save(origen)

    n = herramienta.optimizar(origen, salida, 85)
    assert n == 1
    assert salida.stat().st_size < origen.stat().st_size / 2
    assert len(pypdf.PdfReader(str(salida)).pages) == 1
    assert herramienta.texto(salida) == herramienta.texto(origen) == ["Planta de prueba"]


# ---------------------------------------------------------------- navegador: polígono (escala Municipal)

# Los poligonos se "pulsan" con dispatch_event: el clic sintetico abre el popup en la esquina superior izquierda del mapa, que el panel lateral
# tapa. Un usuario real pulsa donde ve el poligono y el popup queda ahi; por eso tambien los botones del popup se activan con dispatch_event.
def solo_un_popup(page):
    """Espera a que el popup anterior termine de desvanecerse: durante ese instante conviven dos en el DOM."""
    page.wait_for_function("document.querySelectorAll('.leaflet-popup').length === 1", timeout=5000)


def abrir_popup_con(page, fragmento):
    """Abre el popup del primer poligono dibujado cuyo contenido incluye `fragmento`."""
    n = page.locator("path.armadora-poligono").count()
    for k in range(n):
        page.locator("path.armadora-poligono").nth(k).dispatch_event("click")
        solo_un_popup(page)
        if fragmento in page.locator(".leaflet-popup-content").text_content():      # text_content: el encabezado va en mayusculas por CSS
            return
    raise AssertionError(f"ningun poligono tiene {fragmento!r} en su popup")


@pytest.mark.e2e
def test_el_popup_de_un_poligono_con_tres_plantas_ofrece_ver_y_descargar_cada_una(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "Puebla")
    abrir_popup_con(page, "Infografías de las plantas")
    esperadas = [POR_UE[u] for u in (1862, 1864, 1867)]
    popup = page.locator(".leaflet-popup-content")
    assert popup.locator("button[data-infografia-ver]").count() == 3
    assert popup.locator("a.infog-descargar").count() == 3
    for i in esperadas:
        assert rotulo(i) in popup.inner_text()
        enlace = popup.locator(f'a[download="{i["archivo"]}"]')
        assert enlace.get_attribute("href") == f"datos/documentos/infografias_armadoras/{i['archivo']}"
        r = page.request.get(base_url + "/" + enlace.get_attribute("href"))
        assert r.status == 200 and r.headers["content-type"] == "application/pdf" and r.body().startswith(b"%PDF-")
    assert not MARCADORES.search(popup.inner_text())
    assert errores == [], errores


@pytest.mark.e2e
def test_ver_infografia_abre_el_visor_y_escape_lo_cierra_devolviendo_el_foco(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "Puebla")
    abrir_popup_con(page, "AUDI")
    boton = page.locator(".leaflet-popup-content button[data-infografia-ver]")
    assert boton.count() == 1
    boton.focus()                                                       # como quien llega con Tab y pulsa Enter
    boton.dispatch_event("click")
    modal = page.locator(".infog-modal")
    modal.wait_for(state="visible")
    audi = next(i for i in CATALOGO if i["marca"] == "AUDI")
    assert page.inner_text(".infog-modal-titulo") == rotulo(audi)
    assert page.locator("object.infog-pdf").get_attribute("data") == f"datos/documentos/infografias_armadoras/{audi['archivo']}#navpanes=0&view=FitH"
    assert page.locator(".infog-modal a[data-infog=descargar]").get_attribute("href").endswith(audi["archivo"])
    assert page.locator(".infog-modal a[data-infog=pestana]").get_attribute("target") == "_blank"
    page.keyboard.press("Escape")
    modal.wait_for(state="hidden")
    assert page.locator("object.infog-pdf").count() == 0
    assert page.evaluate("document.activeElement.dataset.infografiaVer") == str(audi["id_ue"])
    assert errores == [], errores


@pytest.mark.e2e
def test_cerrar_con_la_equis_y_con_el_fondo(nueva_pagina, base_url):
    page, _ = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "Puebla")
    abrir_popup_con(page, "AUDI")
    page.locator(".leaflet-popup-content button[data-infografia-ver]").dispatch_event("click")
    page.locator(".infog-modal").wait_for(state="visible")
    page.click(".infog-cerrar")
    page.locator(".infog-modal").wait_for(state="hidden")
    page.locator(".leaflet-popup-content button[data-infografia-ver]").dispatch_event("click")
    page.locator(".infog-modal").wait_for(state="visible")
    page.mouse.click(5, 5)                                              # fuera de la caja del visor
    page.locator(".infog-modal").wait_for(state="hidden")


@pytest.mark.e2e
def test_descargar_pdf_entrega_el_archivo_completo(nueva_pagina, base_url):
    page, _ = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "Puebla")
    abrir_popup_con(page, "AUDI")
    audi = next(i for i in CATALOGO if i["marca"] == "AUDI")
    with page.expect_download() as d:
        page.locator(".leaflet-popup-content a.infog-descargar").dispatch_event("click")
    descarga = d.value
    assert descarga.suggested_filename == audi["archivo"]
    assert hashlib.sha256(pathlib.Path(descarga.path()).read_bytes()).hexdigest() == audi["sha256"]


@pytest.mark.e2e
def test_un_poligono_sin_planta_vinculada_no_agrega_botones(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "San Luis Potosí")
    n = page.locator("path.armadora-poligono").count()
    assert n == 2                                                       # fid 9 (BMW y GM con infografia) y fid 10 (GM sin unidad vinculada)
    textos = []
    for k in range(n):
        page.locator("path.armadora-poligono").nth(k).dispatch_event("click")
        solo_un_popup(page)
        textos.append((page.inner_text(".leaflet-popup-content"), page.locator(".leaflet-popup-content .infog-bloque").count()))
    assert {"Sin unidad económica vinculada" in texto: bloques for texto, bloques in textos} == {True: 0, False: 1}
    assert errores == [], errores


@pytest.mark.e2e
def test_si_el_catalogo_no_carga_el_poligono_se_dibuja_igual_sin_botones(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    page.route("**/infografias_indice.json", lambda r: r.fulfill(status=404, body="no existe"))
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "Puebla")
    assert page.locator("path.armadora-poligono").count() == 2
    page.locator("path.armadora-poligono").first.dispatch_event("click")
    solo_un_popup(page)
    assert "Superficie del polígono" in page.inner_text(".leaflet-popup-content")
    assert page.locator(".leaflet-popup-content .infog-bloque, .leaflet-popup-content [data-infografia-ver]").count() == 0
    assert [e for e in errores if not e.startswith("console.")] == [], errores      # sin excepciones: solo el aviso de consola esperado


# ---------------------------------------------------------------- navegador: filtro OEM de la red de proveeduria

def abrir_red(page, base_url):
    iniciar_visor(page, base_url)
    page.evaluate("sessionStorage.setItem('geodash_role', 'client'); showSection('institucional')")   # la seccion exige sesion; el rol se fija sin credenciales
    page.wait_for_function("window.RedProveeduria && RedProveeduria.estado.mapa", timeout=15000)
    page.evaluate("RedProveeduria.activar(true)")
    page.wait_for_function("RedProveeduria.estado.capaEnlaces && RedProveeduria.estado.capaNodos", timeout=30000)


def elegir_oem(page, valor, fichas):
    page.select_option("#rp-oem", value=valor)
    page.wait_for_function(f"document.querySelectorAll('#rp-infografias .infog-ficha').length === {fichas}", timeout=10000)


@pytest.mark.e2e
@pytest.mark.parametrize("grupo", ["Volkswagen", "Nissan", "KIA / Hyundai", "Toyota"])
def test_el_filtro_oem_lista_las_plantas_del_fabricante_con_ficha_y_botones(nueva_pagina, base_url, grupo):
    page, errores = nueva_pagina()
    abrir_red(page, base_url)
    esperadas = [i for i in CATALOGO if i["grupo_oem"] == grupo]
    elegir_oem(page, grupo, len(esperadas))
    lista = page.locator("#rp-infografias details.infog-lista")
    assert lista.get_attribute("open") is not None                      # con un fabricante elegido la lista aparece abierta
    texto = lista.inner_text()
    assert f"Infografías de las plantas de {grupo} ({len(esperadas)})" in texto
    for i in esperadas:
        assert rotulo(i) in texto
    assert lista.locator("button[data-infografia-ver]").count() == len(esperadas)
    assert lista.locator("a.infog-descargar").count() == len(esperadas)
    assert texto.count("Superficie del polígono") == sum(1 for i in esperadas if i["fid_poligono"])    # sin poligono, no hay fila
    assert not MARCADORES.search(texto)
    assert errores == [], errores


@pytest.mark.e2e
def test_desde_el_panel_se_abre_el_visor_de_la_planta_elegida(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    abrir_red(page, base_url)
    elegir_oem(page, "Toyota", 2)
    ficha = page.locator("#rp-infografias .infog-ficha", has_text=rotulo(POR_UE[1762]))
    ficha.locator("button[data-infografia-ver]").click()
    page.locator(".infog-modal").wait_for(state="visible")
    assert page.inner_text(".infog-modal-titulo") == rotulo(POR_UE[1762])
    assert page.locator("object.infog-pdf").get_attribute("data").endswith(POR_UE[1762]["archivo"] + "#navpanes=0&view=FitH")
    page.keyboard.press("Escape")
    assert errores == [], errores


@pytest.mark.e2e
def test_sin_fabricante_la_lista_trae_las_31_plantas_cerrada(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    abrir_red(page, base_url)
    elegir_oem(page, "Volkswagen", 5)
    elegir_oem(page, "", 31)
    lista = page.locator("#rp-infografias details.infog-lista")
    assert lista.get_attribute("open") is None
    assert "Infografías de plantas armadoras (31)" in lista.locator("summary").inner_text()
    assert errores == [], errores


@pytest.mark.e2e
def test_el_popup_de_un_nodo_oem_ofrece_la_infografia_solo_si_existe(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    abrir_red(page, base_url)
    r = page.evaluate("""() => {
        const salida = [];
        RedProveeduria.estado.capaNodos.eachLayer(l => salida.push([l.feature.properties.id_unidad, String(l.getPopup().getContent()).includes('data-infografia-ver')]));
        return salida;
    }""")
    con = {u for u, hay in r if hay}
    assert con and all(u in POR_UE for u in con)
    assert all((u in POR_UE) == hay for u, hay in r), "un nodo con infografia sin botones, o botones sin infografia"
    page.evaluate("""() => { RedProveeduria.estado.capaNodos.eachLayer(l => { if (l.feature.properties.id_unidad === 1756) l.openPopup(); }); }""")
    page.wait_for_selector(".leaflet-popup-content button[data-infografia-ver='1756']")
    page.click(".leaflet-popup-content button[data-infografia-ver='1756']")
    page.locator(".infog-modal").wait_for(state="visible")
    assert page.inner_text(".infog-modal-titulo") == rotulo(POR_UE[1756])
    assert errores == [], errores


# ---------------------------------------------------------------- v0.4.1: boton «Infografia» sobre el minimapa

def abrir_selector(page):
    page.click("#mapa-btn-infografia")
    page.wait_for_selector("#infog-selector:not([hidden])")


@pytest.mark.e2e
def test_el_boton_infografia_lista_las_31_plantas_agrupadas_por_marca(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_selector(page)
    assert page.locator("#infog-selector-planta option[value]:not([value=''])").count() == len(CATALOGO) == 31
    grupos = page.eval_on_selector_all("#infog-selector-planta optgroup", "gs => gs.map(g => [g.label, g.querySelectorAll('option').length])")
    esperados = {}
    for i in CATALOGO:
        esperados[i["marca"]] = esperados.get(i["marca"], 0) + 1
    assert dict(grupos) == esperados and [g[0] for g in grupos] == sorted(esperados), grupos
    # sin planta elegida no hay nada que ver ni descargar
    assert page.eval_on_selector("#infog-selector-ver", "b => b.disabled") is True
    assert page.get_attribute("#infog-selector-descargar", "aria-disabled") == "true"
    assert not MARCADORES.search(page.inner_text("#infog-selector"))
    assert errores == [], errores


@pytest.mark.e2e
def test_elegir_una_planta_permite_ver_y_descargar_su_pdf_y_el_foco_vuelve_al_boton(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    audi = next(i for i in CATALOGO if i["marca"] == "AUDI")
    abrir_selector(page)
    page.select_option("#infog-selector-planta", value=str(audi["id_ue"]))
    assert page.eval_on_selector("#infog-selector-ver", "b => b.disabled") is False
    enlace = page.locator("#infog-selector-descargar")
    assert enlace.get_attribute("aria-disabled") == "false"
    assert enlace.get_attribute("href") == f"datos/documentos/infografias_armadoras/{audi['archivo']}"
    assert enlace.get_attribute("download") == audi["archivo"]
    r = page.request.get(base_url + "/" + enlace.get_attribute("href"))
    assert r.status == 200 and r.headers["content-type"] == "application/pdf" and r.body().startswith(b"%PDF-")
    page.click("#infog-selector-ver")
    page.locator(".infog-modal").wait_for(state="visible")
    assert page.evaluate("document.getElementById('infog-selector').hidden") is True        # la lista cede el sitio al PDF
    assert page.inner_text(".infog-modal .infog-modal-titulo") == rotulo(audi)
    assert page.locator("object.infog-pdf").get_attribute("data").startswith(f"datos/documentos/infografias_armadoras/{audi['archivo']}")
    page.keyboard.press("Escape")
    page.locator(".infog-modal").wait_for(state="hidden")
    assert page.evaluate("document.activeElement && document.activeElement.id") == "mapa-btn-infografia"
    assert errores == [], errores


@pytest.mark.e2e
def test_la_lista_de_plantas_se_cierra_con_escape_con_la_equis_y_con_el_fondo_y_atrapa_el_tabulador(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_selector(page)
    assert page.evaluate("document.activeElement.id") == "infog-selector-planta"            # el foco entra a la lista
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.closest('#infog-selector') !== null")        # y no se escapa al visor de abajo
    for _ in range(4):
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.closest('#infog-selector') !== null")
    page.keyboard.press("Escape")
    assert page.evaluate("document.getElementById('infog-selector').hidden") is True
    assert page.evaluate("document.activeElement.id") == "mapa-btn-infografia"
    abrir_selector(page)
    page.click("[data-infog=cerrar-selector]")
    assert page.evaluate("document.getElementById('infog-selector').hidden") is True
    abrir_selector(page)
    page.mouse.click(5, 5)                                                                  # el fondo oscuro
    assert page.evaluate("document.getElementById('infog-selector').hidden") is True
    assert errores == [], errores


@pytest.mark.e2e
def test_si_el_catalogo_no_carga_el_boton_avisa_y_no_abre_la_lista(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    page.route("**/infografias_indice.json", lambda r: r.fulfill(status=404, body="no existe"))
    iniciar_visor(page, base_url)
    page.click("#mapa-btn-infografia")
    page.wait_for_selector(".infog-aviso-flotante:not([hidden])")
    assert "no están disponibles" in page.inner_text(".infog-aviso-flotante")
    assert page.query_selector("#infog-selector") is None
    assert [e for e in errores if not e.startswith("console.")] == [], errores


# ---------------------------------------------------------------- v0.4.1: se quita «Descargar GeoJSON» del acceso institucional

@pytest.mark.e2e
def test_el_usuario_institucional_ya_no_ve_el_recuadro_descargar_geojson(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    for _ in range(2):                                                   # sin sesion y con sesion
        assert page.locator("#download-menu").count() == 0
        assert page.evaluate("typeof descargarGeoJSON") == "undefined"
        assert "GeoJSON" not in page.inner_text("#map")
        assert "Descargar" not in " ".join(page.eval_on_selector_all(".leaflet-control, .leaflet-control button", "es => es.map(e => e.textContent)"))
        page.evaluate("sessionStorage.setItem('geodash_role', 'client'); checkAuthUI()")
        page.wait_for_timeout(300)
    assert errores == [], errores
