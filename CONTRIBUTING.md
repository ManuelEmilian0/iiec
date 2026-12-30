# Cómo contribuir

Resumen operativo; el detalle y la justificación están en `docs/GIT_ARQUITECTURA.md`.

1. **Una vez por clon:** `git config core.hooksPath .githooks`
2. **Rama corta desde `main`:** `feat/…`, `fix/…`, `data/…`, `perf/…`, `docs/…`, `chore/…`
3. **Commits en español, formato Conventional Commits:** `tipo(alcance): descripción en presente` (≤ 72 caracteres) + cuerpo con el porqué y el hallazgo atendido.
4. **Un commit = una idea.** Datos, herramientas y código del visor van en commits separados.
5. **Fusión a `main` con `--no-ff`** tras pruebas en verde; `main` nunca recibe commits directos.
6. **Datos:** se versionan con su manifiesto sha256. Los originales no se editan a mano: se corrigen con scripts de `tools/etl/` que dejan reporte en `datos/calidad/`.
7. **Base de datos:** las migraciones aplicadas son inmutables; un cambio es una migración nueva.
