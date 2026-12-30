# Visor «Desenvolvimiento y articulación de los núcleos dinámicos de México»
## Documento de traslado para el equipo de desarrollo

**Proyecto:** PAPIIT IN305022, Instituto de Investigaciones Económicas, UNAM
**Responsable de contenido y datos:** Joaquín (IIEc-UNAM)
**Versión del visor documentada:** 2 de diciembre de 2026. Incluye el capítulo de articulación, los cálculos de la MIP sin diagonal y el título nuevo.
**Fecha de este documento:** 8 de diciembre de 2026
**Paquete que acompaña:** `paquete_traslado_visor/`. Está descrito en la sección 12; cada archivo tiene su huella sha256 en `MANIFIESTO.csv`.

---

## 0. En una página

**Qué es.** El visor es un tablero analítico narrativo. Tiene siete capítulos, una sección de exploración por rama, un diccionario de indicadores y una tabla de fuentes. Cuenta tres cosas sobre dos núcleos productivos de México, la **industria automotriz** y el **SEIT** (sector electrónico, informático y de telecomunicaciones):
- cómo se articulan entre sí y con el resto de la economía (Matriz de Insumo-Producto 2018);
- cómo se transformó su balanza comercial entre 2003 y 2025;
- cuánto contenido nacional tiene su producción exportadora.

**Cómo está construido.** Tiene tres capas separadas:
1. **Procesamiento:** scripts de Python que transforman fuentes oficiales del INEGI en tablas.
2. **Capa semántica:** 12 archivos JSON `{rows, meta}`. Son la única fuente de verdad del visor, y cada archivo lleva dentro el texto del script que lo generó.
3. **Presentación:** HTML con JavaScript y d3 v7. Sobre los datos corren 14 cálculos derivados y 40 dibujos, controlados por 30 parámetros de filtro.

**Lo que hay que saber antes de empezar.** El visor original vive en el entorno de tableros de Claude, que le da un objeto global `dash`. Ese objeto carga los datos, calcula, dibuja y guarda los filtros. Fuera de Claude ese objeto no existe. Por eso el paquete incluye `dash-runtime.js`, una implementación propia y abierta de esa misma API, de unas 100 líneas. Con ella el visor **ya corre en cualquier servidor web estático**, sin Claude y sin cambiar una línea de su código. Se comprobó en navegador a 1280 y 420 px de ancho: se dibujaron todas las gráficas, sin errores y con las mismas cifras.

**Ruta recomendada en tres etapas.** Se detalla en la sección 1:
1. **Publicar tal cual:** servir `web/` y embeberlo en el portal con un iframe. Es cuestión de horas.
2. **Integrar los datos:** servir los conjuntos desde una API del portal en lugar de archivos fijos. El cambio en la página se limita a una línea de configuración.
3. **Integración nativa:** reescribir los dibujos como componentes del framework del portal y llevar el procesamiento a un flujo automatizado. Usar este documento como especificación.

---

## 1. Ruta de traslado

### 1.1 Por qué no basta con «pasar el visor y el md»
La idea inicial era entregar el visor y un documento para que el equipo lo recree. El riesgo es que se reconstruya desde capturas o desde las cifras de las gráficas, y entonces se pierden tres cosas:
- **La trazabilidad:** cada número del visor sale de un conjunto de datos y de un cálculo con nombre.
- **Las reglas de rigor** de la sección 7, por ejemplo que nunca se suman dólares con pesos.
- **La posibilidad de actualizar:** cuando el INEGI publique datos nuevos, solo hay que volver a correr los scripts.

Por eso la ruta corregida entrega el **sistema completo**, no una foto. Son cuatro piezas:

| Pieza | Qué es | Dónde está |
|---|---|---|
| Datos | 12 conjuntos JSON más su copia en CSV y su esquema | `web/data/`, `datos/` |
| Procesamiento | Los scripts que producen esos datos y las tablas intermedias que leen | `pipeline/` |
| Presentación | La página original sin modificar más el entorno de ejecución autónomo | `web/` |
| Especificación | Este documento y los inventarios de cálculos, dibujos y parámetros | `inventario/` |

### 1.2 Etapas

**Etapa A. Publicación inmediata (de horas a un día)**
1. Copiar `web/` a cualquier servidor web: Apache, Nginx, Tomcat sirviendo archivos estáticos, o un bucket.
2. Embeber en el portal:
   ```html
   <iframe src="https://<portal>/visor-nucleos/index.html"
           style="width:100%;height:100vh;border:0" title="Visor de los núcleos dinámicos"></iframe>
   ```
3. Requisito: servirlo por HTTP o HTTPS. Abriendo el archivo directo con `file://`, el navegador bloquea la carga de los datos.
4. Para cambiar la identidad gráfica (colores, tipografías) basta con editar `web/tokens.css`.

**Etapa B. Datos desde el portal (de días a una semana)**
1. Cargar los conjuntos de `datos/csv/` en la base de datos del portal. Sirve PostgreSQL; para la capa territorial, PostgreSQL con PostGIS.
2. Exponer un servicio por conjunto que devuelva JSON con la forma `{ "rows": [...] }` o un arreglo de filas. Por ejemplo:
   - en Java: `GET /api/visor/datasets/{id}` con Spring Boot;
   - en Python: el mismo servicio con FastAPI.
3. En `web/index.html` cambiar solo `window.DASH_DATASETS`, de `data/valores.json` a `/api/visor/datasets/valores`, y así con cada conjunto. Nada más cambia.

**Etapa C. Integración nativa (semanas)**
- **Presentación:** reescribir los 40 dibujos como componentes del portal: React, Angular, Vue, un portlet si el portal es Liferay, o Web Components.
  - Cada dibujo está aislado en una función `dash.draw('nombre', el => …)` con sus datos declarados. El inventario `inventario/dibujos.csv` sirve como lista de trabajo.
  - Los 14 cálculos (`inventario/calcs.csv`) son funciones puras. Pueden quedarse en JavaScript o pasar al servidor como vistas SQL o servicios.
- **Procesamiento:** automatizar `pipeline/` con un orquestador (cron, Airflow o Prefect). Cada vez que corra debe regenerar los JSON y el manifiesto, y verificar las cifras de control de la sección 10.
- **Regla de oro:** las cifras se cambian siempre en el procesamiento, nunca a mano en la presentación.

### 1.3 Sobre Power BI y otras plataformas
El mismo conjunto de datos se puede cargar en Power BI, Superset o Metabase: los CSV ya están listos. Varias vistas del visor no tienen equivalente directo en esas herramientas:
- el texto narrativo con cifras vivas;
- la comparación con transparencia entre dos años;
- el cepillo de periodo sobre la serie;
- los cuadrantes con rótulos que evitan encimarse;
- los diagramas espejo.

La ruta A–B–C conserva todo. Una plataforma de tableros sirve como complemento para la exploración interna.

---

## 2. Qué muestra el visor

### 2.1 Hilo argumental
> La balanza comercial de los núcleos se transformó en escala y en signo, pero no en contenido doméstico: el vínculo con proveedores nacionales es la variable que no ha crecido.

El orden de los capítulos sigue ese argumento:
1. Primero la estructura de fondo: cómo se articulan los núcleos en 2018 (capítulo 1).
2. Luego su cara externa: la balanza comercial (capítulos 2 y 3).
3. Después el contenido nacional y la dependencia de insumos importados (capítulos 4 y 5).
4. Por último, los socios comerciales (capítulo 6) y las conclusiones (capítulo 7).

### 2.2 Capítulos y vistas

| # | Capítulo (id en la página) | Vistas o pestañas | Conjuntos y cálculos que usa | Fuente |
|---|---|---|---|---|
| — | Portada (`#portada`) | Título, objetivo, tesis, índice | — | — |
| 1 | Articulación productiva 2018 (`#cap-articulacion`) | Compras y ventas por bloque (al 100 % o en montos) · Destino de las ventas · Proveedores nacionales frente a importados por actividad (espejo) · Por rama: orientación exportadora frente a intensidad importadora (burbujas) | `mip_bloques`, `mip_destino`, `mip_actividad`, `mip_ramas` → cálculo `articulacion` | MIP 2018 |
| 2 | Balanza, orientación y contenido por núcleo (`#cap-saldo`) | Tarjetas de indicadores por núcleo · Balanza (X, M y saldo, 2003–2025) · Desempeño industrial (selector de indicador) · Composición del contenido (año elegible) | `comercio_nucleos`, `resumen_seit`, `desempeno_nucleos`, `vaemg_largo`, `referencias` | Balanza, VAEMG, Censos, MIP |
| 3 | Saldo por rama (`#cap-ramas`) | Comparador de hasta dos series (medida alternable, periodo con selectores, botones rápidos y cepillo, índice con base 100, tarjetas del periodo) · Mapa de calor rama × año · Ranking del periodo · Pequeños múltiplos | `c2_base`, `c2_resumen`, `saldo_ramas` | Balanza |
| 4 | Contenido importado y doméstico (`#cap-contenido`) | Composición por año (barras apiladas) · Tendencias (componente, medida y nivel; rectas de mínimos cuadrados 2003–2018 y 2018–2024) | `vaemg_nucleos`, `vaemg_largo`, `tendencias_vaemg` | VAEMG |
| 5 | Saldo y dependencia (`#cap-dependencia`) | Cuadrantes: saldo normalizado frente a insumos importados, burbuja = exportaciones; comparación con otro año en transparencia con flechas; tarjetas por cuadrante | `dependencia`, `correlacion`, `cuadrantes`, `referencias` | Balanza y VAEMG |
| 6 | Socios (`#cap-socios`) | Por núcleo: saldo bruto frente a saldo en valor agregado · Por rama: saldo con 12 grupos de socios | `cadenas`, `socios_grupos`, `ramas` | Balanza y «cadenas S+C» |
| 7 | Conclusiones (`#cap-conclusiones`) | Cinco hallazgos con cifras vivas | Varios | Todas |
| — | Explorar por rama (`#explorar`) | Ficha 2018 de la rama con su tipo de dato, expresión y etapa · Trayectoria por indicador · Socios por país y año · El núcleo en la MIP | `valores`, `indicadores`, `ramas`, `socios`, `mip_bloques` | Todas |
| — | Diccionario y fuentes (`#diccionario`, `#fuentes`) | Tablas plegables | `indicadores`, `fuentes` | — |

### 2.3 Cifras vivas en el texto
El texto de cada capítulo no lleva números escritos a mano. Cada cifra es un elemento como este:
```html
<b data-draw="num" data-source="comercio_nucleos" data-field="saldo_mmd"
   data-where="nucleo=SEIT&amp;anio=2024" data-fmt="signed1"></b>
```
El dibujo `num` busca la fila que cumple `data-where` en el conjunto `data-source`, toma el campo `data-field` y le da formato según `data-fmt`. Los formatos posibles son `signed1`, `num1`, `num0`, `r2`, `int`, `entero`, `pct1`, `signed2` y `texto`. Así el texto nunca se desfasa de los datos. **Esta convención debe conservarse en cualquier reimplementación.**

---

## 3. Arquitectura

```
FUENTES OFICIALES (INEGI y base «cadenas S+C»)
   │  MIP 2018 (MIP_19 nacional, MIP_38 importada) · Balanza Comercial de Mercancías 2003–2025
   │  Tabla TIGIE–SCIAN 2025 · VAEMG año base 2018 · Censos Económicos 2004–2024 · DENUE 2016–2026
   │  Marco Geoestadístico 2025 · DESC_CC_CS_X2.parquet (descomposición ICIO)
   ▼
PROCESAMIENTO AGUAS ARRIBA  pipeline/aguas_arriba/  (scripts 01–35, Python)
   │  produce tablas intermedias: pipeline/entradas/
   ▼
CAPAS DEL VISOR  pipeline/capas/
   │  26_balanza_e_insumos_importados_mip.py → 26_….csv (MIP por rama, con y sin diagonal)
   │  36_capa_semantica.py  → 36_visor/*.json   (valores, indicadores, ramas, socios, socios_grupos,
   │                                             cadenas, mip_bloques, fuentes, referencias)
   │  38_capa_articulacion.py → 38_articulacion_visor/*.json (mip_destino, mip_actividad, mip_ramas)
   │  37_capa_territorial.py → 37_territorio_visor/*.json (preparada; aún no integrada)
   ▼
CAPA SEMÁNTICA  web/data/*.json  — formato {rows:[…], meta:[{label, value, type, lang}]}
   ▼
PRESENTACIÓN  web/
   index.html  (contenido del visor: texto, controles, contenedores data-draw)
   dash-runtime.js  (API dash: carga, cálculos, dibujos, filtros en la URL)
   vz-base.js  (utilidades VZ, 11 cálculos, formatos, gráfica de líneas genérica, controles genéricos)
   vz-cap0.js  capítulo 1 · vz-historia.js  capítulos 2, 3 (múltiplos) y 6 · vz-cap2.js  capítulo 3
   vz-cap34.js  capítulos 4 (tendencias) y 5 · vz-explorar.js  exploración, diccionario y fuentes
   vz.css + tokens.css  (estilos; los tokens son las variables de diseño)
   vendor/d3.min.js  (d3 v7)
```

**Principio de diseño:** una sola fuente de verdad, con dos caras. La capa semántica alimenta la exposición, que es el visor, y la exploración, que pueden ser Power BI, consultas SQL o CSV. El campo `meta` de cada JSON incluye el texto del script que lo generó; así cualquier número se puede rastrear hasta su código.

---

## 4. Contrato del entorno de ejecución (API `dash`)

Esto es lo que hay que reimplementar o adaptar en cualquier plataforma. El archivo `web/dash-runtime.js` es la referencia funcional.

| Elemento | Firma | Comportamiento |
|---|---|---|
| Declaración de datos | `window.DASH_DATASETS = { id: url }` | Una URL por conjunto. Devuelve `{rows:[…]}` o un arreglo. |
| `dash.data(id)` | `→ {status, data, columns}` | `status` puede ser `loading`, `ok`, `error` o `missing`. Si `id` es un cálculo, lo calcula cuando ya cargaron sus entradas y guarda el resultado. |
| `dash.calc(id, {title, description, inputs, fn})` | `fn(...filasDeCadaEntrada) → filas` | Función pura. El resultado se invalida cuando cambian los datos o los filtros: algunos cálculos leen `dash.params()`. |
| `dash.draw(name, fn)` | `fn(el)` para cada `[data-draw=name]` | Se vuelve a ejecutar cuando cambian los datos, los filtros o el ancho. **No dibuja dentro de elementos con `hidden`.** Cada función limpia y redibuja su contenedor. |
| `dash.onData(fn)` | — | Se ejecuta antes de los dibujos en cada actualización. Lo usan los controles para mostrar u ocultar vistas. |
| `dash.params()` / `dash.setParams(obj)` | — | Estado de los filtros. En la versión autónoma se guarda en el hash de la URL (`#p={…}`), así que un enlace copiado reproduce la vista. |
| `dash.colors` | arreglo | Paleta de series. `[0]` es la automotriz, `[1]` el SEIT; `[2]` y `[3]` las series A y B del capítulo 3. |
| Clases | `.dash-select`, `.dash-skeleton` | Estilo de los selectores y marcador de carga. Están en `tokens.css`. |

**Controles genéricos** (en `vz-base.js`). Cualquier elemento con estos atributos se conecta solo a los filtros, sin código adicional:
- `select[data-param="k"]` actualiza el parámetro `k`; si su valor inicial es número, lo convierte en número.
- `button[data-param][data-value]` funciona como pestaña.
- `[data-vista-of="k"][data-vista="v"]` es una vista visible solo cuando `k` vale `v`.
- `[data-show-if="k=v"]` es un elemento visible solo con esa condición.

---

## 5. Datos

### 5.1 Conjuntos que lee el visor
Hay copia en JSON (`web/data/`) y en CSV (`datos/csv/`). El esquema campo por campo, con tipo, nulos, valores distintos y un ejemplo, está en `datos/esquema.csv`.

| Conjunto | Filas | Campos | Clave | Genera |
|---|---|---|---|---|
| `valores` | 4,452 | rama, anio, fuente, indicador, valor | rama+anio+indicador | 36 |
| `indicadores` | 27 | id, nombre, fuente, unidad, tipo_dato, expresion, etapa, formula, nivel, anios, script, figuras, regla | id | 36 |
| `ramas` | 30 | rama, nombre, nucleo, solo_perimetro_icio, tipo, en_balanza, en_mip, en_censos, en_icio, etiqueta | rama | 36 |
| `socios` | 6,383 | anio, flujo, rama, socio, musd | anio+flujo+rama+socio | 36 |
| `socios_grupos` | 3,864 | rama, anio, socio, X, M, saldo, saldo_n | rama+anio+socio | 36 |
| `cadenas` | 960 | nucleo, anio, socio, medida, X, M, saldo, saldo_n, peso | nucleo+anio+socio+medida | 36 |
| `mip_bloques` | 18 | nucleo, flujo, bloque, mdp | nucleo+flujo+bloque | 36 |
| `fuentes` | 7 | fuente, archivo, sha256, anios, unidad, pasos | fuente | 36 |
| `referencias` | 90 | referencia, anio, indicador, valor | referencia+anio+indicador | 36 |
| `mip_destino` | 10 | nucleo, orden, destino, mdp, pct | nucleo+destino | 38 |
| `mip_actividad` | 40 | nucleo, origen, actividad, mdp, pct | nucleo+origen+actividad | 38 |
| `mip_ramas` | 29 | nucleo, rama, nombre, X, M, produccion, insumos_imp, saldo, orientacion, intensidad_imp, penetracion | nucleo+rama | 38 |

### 5.2 Indicadores de la tabla larga `valores`
El diccionario completo, con fórmula, nivel, script, figuras y regla de comparación de cada indicador, viene en `indicadores`.

| Fuente | Indicadores | Unidad | Años |
|---|---|---|---|
| Balanza comercial | `bc_X`, `bc_M`, `bc_saldo`, `bc_saldo_n` | millones de dólares FOB corrientes; saldo normalizado en % | 2003–2025 |
| VAEMG | `vg_PMG`, `vg_CI_imp`, `vg_CI_nac`, `vg_VAB`, `vg_VAEMG`, `vg_pct_vaemg`, `vg_pct_ci_nac`, `vg_pct_ci_imp` | millones de pesos corrientes; % de la PMG | 2003–2024 |
| MIP 2018 | `mip_X`, `mip_M`, `mip_x`, `mip_Zm`, `mip_saldo`, `mip_orient`, `mip_intens`, `mip_penetr` | millones de pesos de 2018; % | 2018 |
| Censos Económicos | `ce_UE`, `ce_PO`, `ce_PBT`, `ce_VACB` | unidades, personas, millones de pesos | 2003, 2008, 2013, 2018, 2023 |

El tipo de dato de cada indicador es uno de cuatro:
- **Observado:** publicado por el INEGI.
- **Armonizado:** llevado a la rama con una regla explícita.
- **Calculado:** fórmula sobre datos observados o armonizados.
- **Inferido:** equivalencia entre clasificaciones o descomposición del ICIO.

### 5.3 Fuentes originales
Están registradas en el conjunto `fuentes`, con el nombre exacto del archivo y su sha256:

| Fuente | Archivo original | Años |
|---|---|---|
| MIP 2018 (INEGI) | `tabulados_MIP.zip`: MIP_19 nacional, MIP_38 importada | 2018 |
| Balanza Comercial de Mercancías de México (INEGI) | `conjunto_de_datos_bcmm_anual_csv.zip` | 2003–2025 |
| Tabla de correlación TIGIE–SCIAN | `tabla-correlacion-actualizacion-2025.xlsx` | 2025 |
| VAEMG año base 2018 (INEGI) | `tabulados_VAEMG.zip` | 2003–2024 |
| Base «cadenas S+C» (descomposición ICIO) | `DESC_CC_CS_X2.parquet` | 1995–2022 |
| Censos Económicos (INEGI) | 165 zips de datos abiertos | 2003, 2008, 2013, 2018, 2023 |
| Matriz MM3 | `MM3.csv`, solo para trazabilidad | 2018 |

Los originales del INEGI son públicos y no vienen en el paquete por su tamaño; se descargan del sitio del INEGI. Las tablas intermedias que leen las capas sí vienen, en `pipeline/entradas/`.

---

## 6. Cálculos y dibujos

### 6.1 Cálculos derivados (14)
Están en `inventario/calcs.csv`, con su descripción completa.

| Cálculo | Entradas | Qué produce |
|---|---|---|
| `saldo_nucleos` | valores, ramas | Saldo por núcleo y año (sin 3352) |
| `comercio_nucleos` | valores, ramas | X, M y saldo por núcleo y para «Ambos» |
| `resumen_seit` | saldo_nucleos | Años con déficit del SEIT desde 2010 |
| `saldo_ramas` | valores, ramas | X, M y saldo por rama y año |
| `vaemg_nucleos` | valores, ramas | Composición de la producción global por núcleo |
| `dependencia` | valores, ramas | Saldo normalizado, insumos importados y exportaciones por rama, 2003–2024 |
| `correlacion` | dependencia | Correlación de Pearson total y por núcleo |
| `desempeno_nucleos` | valores, ramas | 13 indicadores por núcleo y año |
| `vaemg_largo` | valores, ramas, referencias | Composición: núcleos, ramas y manufactura global |
| `tendencias_vaemg` | vaemg_largo | Pendientes por mínimos cuadrados en 2003–2018 y 2018–2024 |
| `cuadrantes` | dependencia, referencias | Ramas por cuadrante (depende de los filtros) |
| `articulacion` | mip_bloques, mip_destino, mip_ramas | Indicadores de articulación de 2018 |
| `c2_base` | saldo_ramas, comercio_nucleos | Series de ramas y núcleos para el comparador |
| `c2_resumen` | c2_base | Inicio, fin, cambio, tasa de crecimiento media anual, suma y promedio del periodo (depende de los filtros) |

### 6.2 Dibujos (40) y parámetros (30)
- `inventario/dibujos.csv` lista cada dibujo con su archivo y sus conjuntos. Los principales:
  - gráficas: `ar-bloques`, `ar-destino`, `ar-prov`, `ar-ramas`, `chart-flujos`, `chart-desemp`, `chart-comp1`, `c2-series`, `c2-brush`, `c2-calor`, `c2-rank`, `sm-ramas`, `chart-vaemg`, `chart-tend`, `chart-dep`, `chart-cadenas`, `chart-tray`, `chart-socios`, `chart-bloques`;
  - cifras y tarjetas: `num` (101 cifras vivas en el texto), `c2-kpis`, `ficha`;
  - selectores con opciones que vienen de los datos.
- `inventario/parametros.csv` lista los 30 filtros con su valor inicial. Ejemplos:
  - `ar_vista = bloques`, `cap2 = series`, `c2_med = saldo_mmd`;
  - `c2_a = 3344`, `c2_b = 3361`, `c2_ini = 2003`, `c2_fin = 2025`;
  - `anio_dep = 2024`, `dep_cmp = 2003`.

**Convenciones visuales.**
- Paleta de series y orden de colores de la sección 4.
- Línea punteada vertical en 2018, el año de corte amplio.
- Cada gráfica tiene descripción accesible (`role="img"`, `aria-label`) y ventana emergente al pasar el cursor.
- Diseño adaptable, probado a 420 px.
- Las variables de diseño están en `tokens.css` y tienen modo oscuro.

---

## 7. Reglas de rigor
Cualquier reimplementación tiene que respetar estas reglas.

1. **Nunca se suman ni se restan montos de fuentes distintas.** Hay dólares de la balanza y pesos de la MIP, el VAEMG y los Censos. Entre fuentes solo se comparan cocientes.
2. **Ninguna serie se interpola.** Cada fuente aparece solo en los años que cubre.
3. **La MIP se usa sin diagonal.** Se excluye la transacción de cada clase consigo misma en compras, ventas y en la intensidad importadora (decisión del 2 de diciembre de 2026).
   - La orientación exportadora, exportaciones entre producción, no cambia con esto.
   - Las cifras con y sin diagonal están en `pipeline/entradas/26_balanza_e_insumos_importados_mip.csv`.
4. **La rama 3352** (aparatos eléctricos de uso doméstico) solo pertenece al perímetro ICIO del SEIT. Se excluye de los totales de núcleo de la balanza (campo `ramas.solo_perimetro_icio`).
5. **Balanza 2023–2025:** son cifras ajustadas con la tabla de correlación TIGIE–SCIAN 2025.
6. **VAEMG:** se refiere a la producción de las empresas exportadoras integradas a cadenas globales, no a cada dólar exportado. Entre 2016 y 2018 hay un cambio de año base en los insumos nacionales automotrices.
7. **Socios:** la fila «Sin país asignado», que es el total menos la suma de países, se conserva con su signo. El saldo en valor agregado solo cubre bienes intermedios entre seis sectores, por eso su monto siempre es menor que el bruto.
8. **Servicios del SEIT:** solo existen en la MIP y en los Censos. La balanza cubre mercancías.
9. **Censos municipales:** los datos reservados no se imputan. A escala estatal se imputan en proporción a las unidades económicas y se informa el porcentaje imputado.
10. **El nombre del núcleo** es «SEIT». Su clave interna es `ELECTRO_SERV`.

---

## 8. Reproducir el procesamiento

### 8.1 Entorno
- Python 3.11 o posterior.
- Paquetes: `pandas`, `numpy`, `pyarrow`, `openpyxl`, `geopandas`, `shapely`. Los dos últimos solo hacen falta para la capa 37.
- Node.js con `mapshaper` 0.6 (`npm i mapshaper@0.6`), solo para la capa 37.

### 8.2 Volver a generar las capas del visor desde las tablas intermedias
Hay que colocar el contenido de `pipeline/capas/` y de `pipeline/entradas/` en una misma carpeta, respetando las subcarpetas. Luego:
```bash
python 26_balanza_e_insumos_importados_mip.py   # necesita además tabulados_MIP.zip (INEGI) y los scripts 11 y 00 de aguas_arriba/
python 36_capa_semantica.py                     # → 36_visor/*.json y *.csv
python 38_capa_articulacion.py                  # → 38_articulacion_visor/*.json
python 37_capa_territorial.py ./node_modules/.bin/mapshaper   # → 37_territorio_visor/*.json
python 39_paquete_traslado.py <carpeta runtime> # vuelve a armar este paquete y su manifiesto
```
Desde las fuentes originales, la cadena completa son los scripts 01 a 35 de `pipeline/aguas_arriba/`, en orden numérico. Cada uno documenta al inicio sus entradas y salidas.

### 8.3 Correr el visor
```bash
cd web
python -m http.server 8000      # o cualquier servidor estático
# abrir http://localhost:8000/
```

---

## 9. Capa territorial (preparada, no integrada)
`datos_territoriales/` contiene la capa para el panel cartográfico, que aún no está en el visor. Es la tarea 4 del plan de trabajo.

| Archivo | Contenido |
|---|---|
| `geo_unidades.json` | Regiones, entidades y municipios como trazos SVG ya proyectados (Marco Geoestadístico 2025, LCC, lienzo de 1000 de ancho), simplificados con la topología compartida |
| `terr_censos.json` | Región, entidad y municipio × núcleo × censo (2004–2024): unidades económicas, personal ocupado, VACB, producción bruta, participación, cociente de localización y productividad |
| `terr_denue.json` | Municipio × rama × año (DENUE 2016–2026): establecimientos, empleo estimado, establecimientos grandes |
| `terr_puntos.json` | Establecimientos de 251 y más personas con su ubicación proyectada |
| `terr_ramas.json` | Catálogo de las ramas del DENUE por núcleo |

Dos notas:
- En los Censos municipales de 2024, 411 de los 473 municipios con industria automotriz tienen reservado el personal ocupado. A escala municipal se recomienda el DENUE.
- Para un portal con SIG, conviene cargar las geometrías originales (`pipeline/entradas/31_territorio/limites/*.parquet`) en PostGIS y servir teselas vectoriales, en lugar de usar los trazos simplificados.

---

## 10. Cifras de control
Para verificar que una reimplementación reproduce el visor:

| Cifra | Valor |
|---|---|
| Exportaciones de los dos núcleos, 2003 → 2025 (sin 3352) | 90.5 → 403.2 mil millones de dólares |
| Saldo automotriz 2003 / 2018 / 2024 / 2025 | +13.0 / +79.8 / +108.3 / +103.2 mil millones de dólares |
| Saldo SEIT 2003 / 2018 / 2024 / 2025 | +0.8 / −7.2 / −16.8 / −2.4 mil millones de dólares |
| Años con déficit del SEIT desde 2010 | 16 de 16 |
| Saldo de la rama 3361 en 2024 / rama 3344 en 2025 | +87.9 / −64.6 mil millones de dólares |
| VAEMG/PMG, automotriz 2003 → 2024 | 44.4 → 43.4 % |
| VAEMG/PMG, SEIT 2003 → 2024 | 25.2 → 35.0 % |
| Correlación saldo normalizado–insumos importados (rama-año, 2003–2024) | −0.143 (n = 286) |
| MIP 2018 sin diagonal: parte nacional de las compras intermedias | automotriz 48.7 % · SEIT 36.3 % |
| MIP 2018: compras nacionales al otro núcleo | 1.9 % · 1.0 % |
| MIP 2018: compras nacionales al resto de la economía | 76.2 % · 72.6 % |
| Orientación exportadora (X/producción) | automotriz 61.5 % · SEIT 64.1 % · economía 21.3 % |
| Intensidad importadora directa sin diagonal | automotriz 33.3 % · SEIT 37.0 % · economía 14.1 % |

---

## 11. Pendientes del visor
Este es el plan vigente, para que el equipo sepa qué viene. El detalle completo está en `claude/pendientes_nucleos.md` del proyecto.

| # | Tarea | Estado |
|---|---|---|
| 1 | Título nuevo | Hecha |
| 2 | Cálculos de la MIP sin diagonal | Hecha |
| 3 y 5a | Mejorar el capítulo 1 con las gráficas del inventario sobre la MIP: compras abiertas por actividad y rama, cruce clase por clase entre núcleos, gráfica completa de flujos | Siguiente |
| 4a–4d | Panel lateral de territorio sincronizado con los capítulos; espacialización de la MIP primero por reparto de empleo del DENUE y después con cocientes de localización (FLQ) | Datos listos |
| 5b | Gráficas del inventario en los demás capítulos | Pendiente |

Si el equipo hace la integración nativa (etapa C) antes de que terminen estas tareas, conviene acordar quién mantiene cada capa: el contenido y los datos en el IIEc, la plataforma en el equipo de desarrollo. También conviene acordar que los cambios de datos entren siempre por `pipeline/`.

---

## 12. Contenido del paquete

```
paquete_traslado_visor/
├── LEEME_TRASLADO.md            este documento
├── MANIFIESTO.csv               ruta, bytes y sha256 de cada archivo
├── web/                         visor autónomo listo para servir
│   ├── index.html               envoltura + contenido original del visor
│   ├── dash-runtime.js          implementación abierta de la API dash
│   ├── tokens.css               variables de diseño (identidad gráfica)
│   ├── vz.css, vz-*.js          código original del visor, sin modificar
│   ├── vendor/d3.min.js         d3 v7
│   └── data/*.json              12 conjuntos {rows, meta}
├── datos/
│   ├── csv/*.csv                los mismos 12 conjuntos en CSV (UTF-8)
│   └── esquema.csv              campos, tipos, nulos y ejemplos
├── datos_territoriales/*.json   capa 37 (panel de territorio, pendiente)
├── inventario/                  calcs.csv, dibujos.csv, parametros.csv
└── pipeline/
    ├── capas/                   scripts 26, 36, 37, 38 y 39
    ├── entradas/                tablas intermedias que leen las capas (con sus subcarpetas)
    └── aguas_arriba/            scripts 01–35 del procesamiento completo
```

**Licencia y uso de datos.** Las cifras derivan de información pública del INEGI, sujeta a sus términos de libre uso: se cita la fuente en cada gráfica. La base «cadenas S+C» es una elaboración propia del proyecto a partir de la descomposición de la matriz ICIO. Su difusión pública debe acordarse con el responsable del proyecto.
