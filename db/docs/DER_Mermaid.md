# Diagramas entidad-relacion (generados)

Generado desde las llaves foraneas reales de la base. Las tablas de otros esquemas aparecen solo con sus llaves. Regenerar con `tools/db/generar_diccionario.py`.

## A nucleo geo cat emp

```mermaid
erDiagram
    cat_estrato {
        smallint estrato_id PK
    }
    cat_familia_proveeduria {
        smallint familia_id PK
    }
    cat_industria_agrupada {
        text codigo PK
    }
    cat_ipc {
        integer ipc_id PK
        smallint tier_preliminar FK
        smallint tier_recomendado FK
    }
    cat_ipc_familia {
        integer ipc_id PK, FK
        smallint familia_id PK, FK
    }
    cat_nivel_institucional {
        text codigo PK
    }
    cat_scian_nodo {
        character_varying codigo PK
        character_varying padre FK
    }
    cat_tier {
        smallint tier_id PK
    }
    doc_fuente_documental {
        integer id_fuente PK
    }
    emp_empresa_grupo {
        integer id_empresa PK
    }
    emp_evidencia_registro {
        bigint id_evidencia PK
        integer id_ue FK
        integer id_fuente FK
    }
    emp_ue_correccion {
        bigint id_correccion PK
        integer id_ue FK
        text id_archivo_reporte FK
    }
    emp_ue_familia {
        integer id_ue PK, FK
        smallint familia_id PK, FK
    }
    emp_ue_tier {
        integer id_ue PK, FK
        smallint tier_id PK, FK
    }
    emp_unidad_economica {
        integer id_ue PK
        character_varying scian FK
        smallint estrato_id FK
        character cvegeo_mun FK
        geometry geom
        integer id_empresa FK
        text industria_agrupada FK
        text nivel_inst_parcial FK
        text id_archivo_origen FK
    }
    geo_entidad {
        character cve_ent PK
        smallint region_id FK
        geometry geom
    }
    geo_municipio {
        character cvegeo_mun PK
        character cve_ent FK
        geometry geom
    }
    geo_region {
        smallint region_id PK
        geometry geom
    }
    meta_archivo_datos {
        text ruta PK
    }
    cat_tier |o--o{ cat_ipc : "tier_preliminar"
    cat_tier |o--o{ cat_ipc : "tier_recomendado"
    cat_familia_proveeduria ||--o{ cat_ipc_familia : "familia_id"
    cat_ipc ||--o{ cat_ipc_familia : "ipc_id"
    cat_scian_nodo |o--o{ cat_scian_nodo : "padre"
    doc_fuente_documental |o--o{ emp_evidencia_registro : "id_fuente"
    emp_unidad_economica ||--o{ emp_evidencia_registro : "id_ue"
    meta_archivo_datos |o--o{ emp_ue_correccion : "id_archivo_reporte"
    emp_unidad_economica ||--o{ emp_ue_correccion : "id_ue"
    cat_familia_proveeduria ||--o{ emp_ue_familia : "familia_id"
    emp_unidad_economica ||--o{ emp_ue_familia : "id_ue"
    emp_unidad_economica ||--o{ emp_ue_tier : "id_ue"
    cat_tier ||--o{ emp_ue_tier : "tier_id"
    geo_municipio |o--o{ emp_unidad_economica : "cvegeo_mun"
    cat_estrato |o--o{ emp_unidad_economica : "estrato_id"
    meta_archivo_datos |o--o{ emp_unidad_economica : "id_archivo_origen"
    emp_empresa_grupo |o--o{ emp_unidad_economica : "id_empresa"
    cat_industria_agrupada |o--o{ emp_unidad_economica : "industria_agrupada"
    cat_nivel_institucional |o--o{ emp_unidad_economica : "nivel_inst_parcial"
    cat_scian_nodo |o--o{ emp_unidad_economica : "scian"
    geo_region ||--o{ geo_entidad : "region_id"
    geo_entidad ||--o{ geo_municipio : "cve_ent"
```

## B oem

```mermaid
erDiagram
    doc_fuente_documental {
        integer id_fuente PK
    }
    emp_unidad_economica {
        integer id_ue PK
    }
    geo_entidad {
        character cve_ent PK
    }
    meta_archivo_datos {
        text ruta PK
    }
    oem_contexto {
        integer id_ue PK, FK
        text dimension PK
    }
    oem_contexto_fuente {
        integer id_ue PK, FK
        text dimension PK, FK
        integer id_fuente PK, FK
    }
    oem_evaluacion_urbana {
        integer id_ue PK, FK
        text criterio PK
        integer id_fuente FK
    }
    oem_inversion {
        integer id_inversion PK
        integer id_ue FK
        integer id_fuente FK
    }
    oem_oem_modelo {
        integer id_ue PK, FK
        text modelo PK
        text tren_motriz PK
    }
    oem_oem_planta {
        integer id_ue PK, FK
    }
    oem_planta_poligono {
        integer id_ue PK, FK
        smallint fid_poligono PK, FK
    }
    oem_poligono_planta {
        smallint fid_poligono PK
        character cve_ent FK
        geometry geom
        text id_archivo_origen FK
    }
    oem_uso_suelo_serie {
        integer id_ue PK, FK
        text serie PK
    }
    oem_oem_planta ||--o{ oem_contexto : "id_ue"
    doc_fuente_documental ||--o{ oem_contexto_fuente : "id_fuente"
    oem_contexto ||--o{ oem_contexto_fuente : "id_ue+dimension"
    doc_fuente_documental |o--o{ oem_evaluacion_urbana : "id_fuente"
    oem_oem_planta ||--o{ oem_evaluacion_urbana : "id_ue"
    doc_fuente_documental ||--o{ oem_inversion : "id_fuente"
    oem_oem_planta ||--o{ oem_inversion : "id_ue"
    oem_oem_planta ||--o{ oem_oem_modelo : "id_ue"
    emp_unidad_economica ||--o| oem_oem_planta : "id_ue"
    oem_poligono_planta ||--o{ oem_planta_poligono : "fid_poligono"
    oem_oem_planta ||--o{ oem_planta_poligono : "id_ue"
    geo_entidad |o--o{ oem_poligono_planta : "cve_ent"
    meta_archivo_datos |o--o{ oem_poligono_planta : "id_archivo_origen"
    oem_oem_planta ||--o{ oem_uso_suelo_serie : "id_ue"
```

## C red proveeduria

```mermaid
erDiagram
    cat_scian_nodo {
        character_varying codigo PK
    }
    cat_tier {
        smallint tier_id PK
    }
    doc_fuente_documental {
        integer id_fuente PK
    }
    emp_unidad_economica {
        integer id_ue PK
    }
    red_corrida_modelo {
        integer id_corrida PK
    }
    red_enlace_inferido {
        integer id_corrida PK, FK
        integer id_proveedor PK, FK
        integer id_comprador PK, FK
        smallint tier_proveedor FK
        smallint tier_comprador FK
    }
    red_metrica_nodo {
        integer id_corrida PK, FK
        integer id_ue PK, FK
    }
    red_mip_coeficiente {
        integer id_coef PK
        character_varying scian_proveedor FK
        character_varying scian_comprador FK
        integer id_fuente FK
    }
    red_vinculo_conocido {
        integer id_vinculo PK
        integer id_proveedor FK
        integer id_comprador FK
        integer id_fuente FK
    }
    emp_unidad_economica ||--o{ red_enlace_inferido : "id_comprador"
    red_corrida_modelo ||--o{ red_enlace_inferido : "id_corrida"
    emp_unidad_economica ||--o{ red_enlace_inferido : "id_proveedor"
    cat_tier ||--o{ red_enlace_inferido : "tier_comprador"
    cat_tier ||--o{ red_enlace_inferido : "tier_proveedor"
    red_corrida_modelo ||--o{ red_metrica_nodo : "id_corrida"
    emp_unidad_economica ||--o{ red_metrica_nodo : "id_ue"
    doc_fuente_documental ||--o{ red_mip_coeficiente : "id_fuente"
    cat_scian_nodo ||--o{ red_mip_coeficiente : "scian_comprador"
    cat_scian_nodo ||--o{ red_mip_coeficiente : "scian_proveedor"
    emp_unidad_economica ||--o{ red_vinculo_conocido : "id_comprador"
    doc_fuente_documental ||--o{ red_vinculo_conocido : "id_fuente"
    emp_unidad_economica ||--o{ red_vinculo_conocido : "id_proveedor"
```

## D documentacion metadatos app

```mermaid
erDiagram
    app_api_cliente {
        uuid id PK
    }
    app_bitacora {
        bigint id PK
        uuid usuario_id FK
        uuid cliente_id FK
    }
    app_trabajo_render {
        uuid id PK
    }
    app_usuario {
        uuid id PK
    }
    doc_fuente_documental {
        integer id_fuente PK
    }
    meta_archivo_datos {
        text ruta PK
        text capa_id FK
        integer id_fuente FK
        text deriva_de FK
    }
    meta_calidad_resultado {
        text capa_id PK, FK
        text prueba_id PK
        timestamp_with_time_zone fecha PK
    }
    meta_capa {
        text capa_id PK
        geometry extension
        integer id_fuente FK
    }
    meta_migracion {
        text version PK
    }
    app_api_cliente |o--o{ app_bitacora : "cliente_id"
    app_usuario |o--o{ app_bitacora : "usuario_id"
    meta_capa |o--o{ meta_archivo_datos : "capa_id"
    meta_archivo_datos |o--o{ meta_archivo_datos : "deriva_de"
    doc_fuente_documental |o--o{ meta_archivo_datos : "id_fuente"
    meta_capa ||--o{ meta_calidad_resultado : "capa_id"
    doc_fuente_documental |o--o{ meta_capa : "id_fuente"
```
