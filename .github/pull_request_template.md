## Qué cambia y por qué
<!-- Una o dos frases. Enlaza el hallazgo (p. ej. BUG-05, DAT-03) del Plan Maestro. -->

## Tipo
- [ ] feat · [ ] fix · [ ] data · [ ] perf · [ ] docs · [ ] chore

## Antes de pedir revisión (cero regresiones)
- [ ] `pytest tests db/pruebas -q` en verde
- [ ] Si cambian datos: `python tools/git/manifiesto.py generar` y el manifiesto va en este mismo PR
- [ ] Si cambia el esquema: migración **nueva** (nunca editar una aplicada) y `tools/db/generar_diccionario.py` regenerado
- [ ] Ningún dato inventado; toda cifra nueva tiene fuente (APA 7) o se marca «sin dato»
- [ ] Capturas antes/después si cambia el visor (escritorio y < 481 px)

## Decisiones que requieren aprobación del IIEc
<!-- Lista las que quedan abiertas; si no hay, escribir «ninguna». -->
