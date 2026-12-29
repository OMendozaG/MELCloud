# Mantenimiento de MELCloud clásico

## Antes de cada sesión de trabajo

1. Ejecuta `git status -sb`, `git remote -v` y `git fetch --prune --tags origin`.
   El origen de este proyecto es https://github.com/OMendozaG/MELCloud.
   Comprueba la rama de trabajo y conserva los cambios del usuario.
2. Ejecuta `python tools/check_upstream.py` desde el repositorio completo.
   Compara la última versión estable y la rama dev de
   https://github.com/home-assistant/core con el registro del final.
   La ruta es [homeassistant/components/melcloud](https://github.com/home-assistant/core/tree/dev/homeassistant/components/melcloud).
   Revisa también [las pruebas](https://github.com/home-assistant/core/tree/dev/tests/components/melcloud).
   Este proyecto usa MELCloud clásico. Excluye la integración independiente
   `melcloud_home` y su cliente `aiomelcloudhome`.
3. La herramienta compara los archivos con la importación inicial, no con las
   modificaciones locales. Para detectar cambios posteriores, revisa los
   commits entre los SHA registrados y los nuevos, filtrando ambas rutas.
   Usa la API de commits de GitHub con `path`, `sha` y paginación o un checkout
   independiente de Core. Inspecciona los parches, las pruebas y las PR abiertas
   de MELCloud clásico. Si se reescribió el historial, compara los árboles.
   Revisa el manifiesto y python-melcloud, incluidos el formato de las órdenes,
   las respuestas pendientes, los límites del servicio y la autenticación.
4. Si hay correcciones aplicables, intégralas en una rama temporal conservando
   las mejoras locales. Mantén la procedencia de los parches. No reemplaces
   toda la carpeta ni incorpores otras integraciones de Core. Documenta qué
   se incorpora y qué se aplaza. El primer commit de este repo conserva los
   archivos oficiales y la licencia para facilitar las comparaciones.
5. Tras **cada** comprobación actualiza el registro con fecha y hora UTC real,
   tag estable, SHA de Core y últimos cambios en las dos rutas, decisiones y
   trabajo pendiente. Si no hay acceso a GitHub conserva la última verificación
   correcta y anota el intento fallido por separado.

## Compatibilidad y pruebas

- Mantén Apache-2.0, los créditos y las notas de modificación. Conserva el
  dominio melcloud, los identificadores y las entradas de Core. Usa la sesión
  HTTP compartida. Nunca publiques tokens, direcciones, cuentas o capturas reales.
- Comprueba que las escrituras agrupadas no se repiten ni se tratan como una
  lectura. El color pendiente cambia al confirmar con un GET independiente.
  No atribuyas a un usuario el arranque, las medidas ambientales ni el eco local.
  Prueba lamas, ventilador, modos, consigna, encendido, zonas y ACS.
- `controls.py` depende de partes internas de python-melcloud 0.1.3, entre
  ellas `_state`, `_client`, la conversión de modos de zona y los indicadores de
  escritura. Comprueba estos contratos en cada actualización.
- Linux, Python 3.14. Instala `requirements-test.txt`, ejecuta `ruff check .`,
  `python -m compileall -q custom_components tests tools` y `python -m pytest -q`.
  Con Node y playwright-core ejecuta `CHROME_BIN=/ruta/a/chrome node tests/card.cjs`.
  Revisa Hassfest y Marketplace. La advertencia de dominio integrado es esperada.
  Separa evidencia simulada y pruebas físicas. Comprueba que el tag coincide
  con el manifiesto y que el ZIP incluye manifest.json en la raíz.
  Mantén el repositorio personalizado instalable desde main sin zip_release.
  Publica versiones solo con autorización del usuario.

## Última revisión verificada

2026-12-29 05:13 UTC. Importación inicial `7c28e8e8dce6bf98d904d6629af4703df8d3170b`.
Los 17 archivos de la integración coinciden con la versión estable en ese commit.

| Rama o tag | SHA Core | Último cambio de integración | Último cambio de pruebas |
| --- | --- | --- | --- |
| 2026.12.4 | cd52891c1d391d0dcb625381e3a9462a06baab25 | 879a049771dbcb9e2e176f76bb6166fb408bc430 | 5bcfc58d8d8184f93517c233ad8f6a6ee8b6dec1 |
| dev | a450bf453b503933f188d9e62c7a6023693d6a19 | 8e821db7d6f21715cc8a21a4bc9344d8ad4ba64d | 862a1b760eadbb2693b34d615385d23a9e1ad0a5 |

Único cambio del componente en dev respecto a la base estable, #195969 en
climate.py. Adoptado ClimateServiceArgument y verificado en 2026.12.4.
#197161 cambia las pruebas de instantáneas de Core. #193947 propone reducir
la caché de configuración de 30 a 5 minutos, pendiente de revisión upstream.
Se mantienen los 30 minutos y el sondeo oficial de 15 minutos. #199382 afecta
a MELCloud Home y queda fuera. Probado con python-melcloud 0.1.3 y equipos
simulados. Falta contraste con hardware y una cuenta real.
