# MELCloud Live para Home Assistant

[Descargar la beta 1](https://github.com/OMendozaG/MELCloud/releases/download/v1.0.0b1/melcloud.zip) · [Versiones](https://github.com/OMendozaG/MELCloud/releases) · [Informar de un problema](https://github.com/OMendozaG/MELCloud/issues)

Esta versión comunitaria amplía la [integración oficial MELCloud](https://www.home-assistant.io/integrations/melcloud/)
para el servicio clásico de Mitsubishi Electric en `app.melcloud.com`. Funciona
con los equipos aire-aire y aire-agua que admite esa integración. **MELCloud
Home es un servicio distinto** con su propia integración.

| Orden pendiente | Lectura confirmada |
| :---: | :---: |
| ![Consigna pendiente en ámbar](docs/pending.png) | ![Consigna confirmada en frío](docs/active.png) |

Capturas de la tarjeta con datos simulados. La beta se ha probado con Home
Assistant Core 2026.12.4 y python-melcloud 0.1.3. Falta validación física.

## Instalar

Requiere Home Assistant Core 2026.12 o posterior. Haz una copia de seguridad
y pausa las automatizaciones que cambian el equipo durante la actualización.
El dominio sigue siendo `melcloud`. La versión personalizada sustituye a la
integrada mientras esté instalada. Es normal que Home Assistant avise de ello.
**Conserva la entrada existente**. Se mantienen los identificadores oficiales.

1. En Marketplace abre **Añadir desde enlace** y pega
   `https://github.com/OMendozaG/MELCloud`. En HACS usa **Repositorios
   personalizados** y el tipo **Integración**.
2. En la ficha elige **Instalar otra versión → v1.0.0b1**. Activa versiones
   preliminares si hace falta. Si solo aparece `main`, puedes instalar esa
   rama o usar el ZIP para obtener exactamente la beta.
3. Reinicia Home Assistant y recarga el navegador. Si aún no tienes la entrada,
   entra en **Ajustes → Dispositivos y servicios → Añadir integración → MELCloud**
   e inicia sesión en tu cuenta clásica.

**Instalación manual.** Extrae `melcloud.zip` en
`/config/custom_components/melcloud/`. El archivo `manifest.json` debe quedar
directamente dentro de esa carpeta. Reinicia Home Assistant.

**Volver a la original.** Retira la tarjeta de tus paneles, desinstala solo
el paquete personalizado o mueve su carpeta fuera de `custom_components`.
Reinicia Home Assistant. Si sigue registrado, quita el recurso
`/melcloud/melcloud-card.js` del panel. Conserva la entrada de MELCloud.

## Mostrar los cambios al instante

Edita el panel, añade la tarjeta **MELCloud Live** y elige una entidad del
equipo. También puedes usar una tarjeta manual con el identificador real.

```yaml
type: custom:melcloud-card
entity: climate.salon
name: Salón
```

La integración registra la tarjeta al arrancar. Si gestionas los recursos en
YAML puedes añadir `/melcloud/melcloud-card.js` como módulo JavaScript si no
se carga. Usa otra instancia de la misma tarjeta para una zona, un
`water_heater`, el `select` del método de control o el `number` de impulsión.

- La tarjeta refleja al instante el encendido, modo, temperatura, ventilador
  y lamas disponibles. En ámbar aparece **Pendiente**. El color del modo
  activo vuelve cuando MELCloud devuelve el ajuste en una lectura independiente
  sin órdenes pendientes. Esto confirma la información de la nube. El equipo
  físico puede tardar más en responder.
- El envío agrupa las ediciones durante 400 ms. Una lectura inicial se solicita
  tras el envío. Si la nube sigue procesando, se comprueba de nuevo en torno
  a cada minuto durante un máximo de 150 s. Un error o falta de confirmación
  muestra **Sin confirmar** y retira la vista provisional. No se repite
  automáticamente la orden. Comprueba el equipo antes de insistir.
- La tarjeta nativa de Home Assistant puede mostrar los valores provisionales
  pero decide sus propios colores. Los colores de las capturas requieren
  **MELCloud Live**. La sesión de la nube es la compartida de Home Assistant.

## Manejado manualmente

El nuevo sensor de fecha y hora aparece una vez por equipo físico. Cada lectura
válida compara los ajustes con la referencia anterior. La primera la establece.
Un cambio de consigna, modo, encendido, velocidad o lamas desde el mando, la app
u otra fuente actualiza la fecha. En aire-agua también se comparan las zonas,
la impulsión y el agua caliente. Las temperaturas medidas y el ciclo automático
de funcionamiento quedan fuera.

Se registra la **hora de detección**. El sondeo normal de Core es de 15 minutos.
Una programación externa puede parecer un ajuste manual. Los cambios deshechos
entre lecturas o que coincidan con una orden local pueden pasar inadvertidos.
El sensor conserva su fecha tras un reinicio y la primera lectura vuelve a
fijar la referencia. Antes del primer cambio externo la fecha es desconocida.

```jinja
{{ state_attr('climate.salon', 'last_manual_change') }}
```

Para automatizaciones revisa que la entidad esté disponible, que
`command_pending` sea falso y que `command_error` esté vacío. Mientras espera,
`assumed_state` es verdadero y `pending_fields` enumera los ajustes provisionales.
La finalización de la llamada de servicio por sí sola no acredita el cambio.

## Validación física pendiente

En un único equipo prueba una consigna permitida, un cambio rápido seguido de
otro y ambas lamas si están disponibles. Contrasta el color confirmado con la
app y la unidad. Cambia luego la consigna desde el mando y espera al siguiente
sondeo. Comprueba que la hora avanza solo una vez, también después de recargar.
Evita compartir credenciales, números de serie o registros sin anonimizar.

## Procedencia

Derivado de [home-assistant/core 2026.12.4](https://github.com/home-assistant/core/tree/2026.12.4/homeassistant/components/melcloud),
con créditos a los colaboradores de Home Assistant y al mantenedor de la
integración original, @erwindouna. [Licencia Apache 2.0](LICENSE.md) ·
[Cambios y atribución](NOTICE) · [Revisión de upstream](AGENTS.md).
