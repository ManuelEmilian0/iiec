# Arquitectura de git del Geovisualizador IIEc

Fecha: 2026-12-08 · Atiende SEC-09 (sin control de versiones ni pruebas) · Estado: repositorio inicializado, línea base etiquetada, ramas de trabajo ya integradas con el flujo descrito aquí.

## 1. Principios

1. **`main` siempre es publicable.** Solo recibe fusiones de ramas cuyas pruebas pasan; nunca commits directos.
2. **Todo cambio es reversible.** Un commit = una idea; una rama = un hallazgo o tarea; la fusión `--no-ff` deja un punto único para revertir (`git revert -m 1 <merge>`).
3. **Los datos son ciudadanos de primera clase.** Se versionan byte-exactos, con huella sha256 en un manifiesto y sin editarse a mano: se corrigen con scripts que dejan reporte.
4. **Código, datos y herramientas van en commits separados**, para poder revertir uno sin tocar los demás.

## 2. Ramas

| Rama | Origen → destino | Vida | Ejemplo real de este repositorio |
|---|---|---|---|
| `main` | — | permanente, protegida | merges `0ed376d`, `74b968b` |
| `feat/<tema>` | main → main | corta | `feat/armadoras-poligonos-municipal` |
| `fix/<hallazgo>` | main → main | corta | `fix/bug-05-valores-simulados`, `fix/bug-01-pestana-panel-movil` |
| `data/<tema>` | main → main | corta | `data/auditoria-capas`, `data/directorio-y-base-armadoras` |
| `perf/`, `docs/`, `chore/` | main → main | corta | — |
| `release/x.y` | main → tag | solo si hay congelamiento | — |

Etiquetas: `v0.0.0-baseline` (estado previo a las mejoras) y `v0.1.0` (cierre del Entregable 1, ver `CHANGELOG.md`). Versionado semántico (Preston-Werner, s. f.); 0.x mientras el Entregable 1 se consolida, 1.0.0 cuando el backend reemplace los archivos estáticos.

## 3. Commits

Formato de Commits Convencionales (Commits Convencionales, s. f.) en español: `tipo(alcance): descripción en presente` (≤ 72 caracteres), cuerpo con el porqué y el hallazgo atendido (p. ej. `BUG-05`, `DAT-03`).

- Tipos: `feat`, `fix`, `data`, `perf`, `docs`, `chore`, `test`, `refactor`.
- Alcances usados: `municipal`, `panel`, `modulos`, `datos`, `etl`, `db`, `ci`, `git`.
- Un commit de datos nunca mezcla código; lleva en el cuerpo la regla aplicada y la ruta del reporte en `datos/calidad/`.

## 4. Qué se versiona y cómo

| Tipo de archivo | Tratamiento | Razón |
|---|---|---|
| Código (`.js .html .css .py .sql .md .yml .sh`) | texto, fin de línea LF | diffs legibles; evita ruido CRLF de Windows |
| Datos (`.geojson .csv .json`) | byte-exactos, `-text -diff` | el CSV del directorio está en cp1252: convertir el fin de línea lo corrompería |
| Binarios (`.xlsx .docx .pdf .png .gpkg .parquet .zip`) | `binary` | no se fusionan |
| Entregables regenerables (`Plan_Maestro*.xlsx`, `Como_funciona*.docx`, paquetes `.zip`) | **ignorados** | se reproducen desde el repositorio; versionarlos duplica el peso |
| Secretos | ignorados por `.gitignore` y bloqueados por el hook | nunca deben entrar al historial |

**Manifiesto de datos:** `datos/manifiesto/MANIFIESTO.csv` (ruta, sha256, bytes) de `datos/geo/`, `datos/tablas/`, `datos/modelos/tablas/` y `datos/calidad/`. `python3 tools/git/manifiesto.py verificar` falla si un dato cambia sin actualizar el manifiesto en el mismo commit. Así «¿qué versión del directorio está en producción?» tiene respuesta exacta (DAT-01/DAT-02).

## 5. Barreras automáticas

| Barrera | Dónde | Qué bloquea |
|---|---|---|
| Hook `pre-commit` (`.githooks/`, activar con `git config core.hooksPath .githooks`) | máquina del autor | credenciales, archivos > 50 MB, JSON/GeoJSON inválido, JS con error de sintaxis, cambios de datos sin manifiesto |
| CI `sintaxis-y-datos` (`docs/ci_propuesto/ci.yml`, por copiar a `.github/workflows/`) | GitHub Actions | sintaxis JS/Python y manifiesto al día |
| CI `visor` | GitHub Actions | `pytest tests`: carga, polígonos municipales, BUG-01, BUG-05, datos de armadoras y validez/peso de capas |
| CI `base-de-datos` | GitHub Actions, servicio PostGIS 16-3.4 | migraciones, carga de datos reales, 26 reglas y diccionario de datos al día |
| Plantilla de PR | `docs/ci_propuesto/pull_request_template.md` | lista de cero regresiones y decisiones abiertas |

**Protección de `main` (se configura una vez en el remoto):** exigir PR, los tres jobs de CI en verde, historial lineal de fusión `--no-ff`, sin *force push* y sin borrar la rama.

## 6. Peso del repositorio y Git LFS

Hoy el archivo versionado más grande pesa 27.8 MB y `.git` ocupa 137 MB (objetos sueltos; `git gc` lo compacta). Está por debajo de los umbrales de GitHub (aviso a 50 MiB, bloqueo a 100 MiB; GitHub, s. f.), así que **LFS no es urgente**, pero cada versión nueva de una capa pesada se suma al historial completo.

Plan de activación (cuando haya remoto y `git-lfs` instalado): descomentar las reglas de `.gitattributes`, migrar el historial con `git lfs migrate import --include="datos/geo/**/*.geojson,*.parquet"` **antes** del primer `push` y comunicar a todo el equipo que debe re-clonar. Alternativa si no se desea LFS: publicar las capas pesadas como activos de *release* y versionar solo su manifiesto. Decisión pendiente del IIEc.

## 7. Flujo de trabajo (resumen)

```bash
git switch main && git switch -c fix/<hallazgo>
# … cambios + pruebas locales …
git add -p                                  # separar ideas
git commit -m "fix(alcance): descripción"   # el hook revisa
git switch main && git merge --no-ff fix/<hallazgo>
git tag -a v0.x.y -m "…"                     # solo en cierres
```

Revertir una entrega completa: `git revert -m 1 <commit-de-merge>`. Volver al estado original: `git checkout v0.0.0-baseline`.

## 8. Lo que falta (fuera de esta entrega)

- Remoto (GitHub/GitLab institucional) y protección de `main`: requiere cuenta y política del IIEc.
- Copiar `docs/ci_propuesto/ci.yml` y la plantilla de PR a `.github/` (las herramientas remotas no pueden escribir ahí), activar el CI en el remoto y registrar el resultado de la primera ejecución. El YAML está validado en sintaxis, pero no se ha ejecutado.
- Decidir LFS vs. activos de *release* (sección 6).

## Fuentes

Commits Convencionales. (s. f.). *Commits Convencionales 1.0.0*. Recuperado el 8 de diciembre de 2026, de https://www.conventionalcommits.org/es/v1.0.0/

GitHub. (s. f.). *About large files on GitHub*. GitHub Docs. Recuperado el 8 de diciembre de 2026, de https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github

Preston-Werner, T. (s. f.). *Versionado semántico 2.0.0* (I. Baeza Cabrera, Trad.). Recuperado el 8 de diciembre de 2026, de https://semver.org/lang/es/
