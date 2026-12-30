# CI y plantilla de PR propuestos

Las herramientas remotas no pueden escribir en `.github/` (ubicación protegida), así que estos dos archivos se entregan aquí. Para activarlos, **copiarlos a mano** cuando exista el remoto:

```bash
mkdir -p .github/workflows
cp docs/ci_propuesto/ci.yml .github/workflows/ci.yml
cp docs/ci_propuesto/pull_request_template.md .github/pull_request_template.md
```

`ci.yml` ejecuta tres trabajos: sintaxis y manifiesto de datos, pruebas del visor (Playwright) y pruebas de la base de datos con un servicio PostGIS 16-3.4. Su sintaxis YAML fue validada; **no se ha ejecutado** porque aún no hay remoto.
