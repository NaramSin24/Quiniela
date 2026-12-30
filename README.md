# Quiniela estadística

Web para el móvil que calcula la probabilidad de 1, X y 2, recomienda una apuesta según el gasto y estima el pleno al 15: <https://naramsin24.github.io/Quiniela/>

**Lo normal en la quiniela es perder dinero.**

## De dónde salen los pronósticos

- **Con cuotas**, de las cuotas medias de las casas de apuestas, quitando su margen sin infravalorar al favorito.
- **Sin cuotas**, de un modelo de goles: dos regresiones de Poisson (goles del local y del visitante) con la corrección de Dixon-Coles. Las variables son la diferencia de Elo, la división, el descanso y las medias recientes de goles, goles esperados, tiros a puerta, córners y puntos, en total, en casa o fuera y en los últimos cinco partidos.

Se probó a mezclar las cuotas con el modelo y a usar *gradient boosting*, Pi-Ratings, ataque y defensa por equipo, un modelo por división o calibración posterior: ninguna mejoró de forma apreciable.

## Cuánto acierta

`metricas.json` guarda el resultado de la prueba histórica y la app lo muestra en «¿Cuánto acierta?». Se recalcula en cada actualización: cada temporada desde 2012-13 se pronostica con un modelo que solo ha visto partidos anteriores. Incluye acierto, Brier, log-loss, RPS y calibración, por división y por temporada.

Para repetirla (Python 3.12):

    pip install -r requirements.txt
    python build.py        # descarga los datos, repite la prueba y genera la web
    python validar.py      # repite solo la prueba y muestra la tabla completa

## Archivos

| Archivo | Qué hace |
|---|---|
| `modelo.py` | Datos, variables, modelo de goles y cuotas. Lo usan la app y la prueba |
| `jornada.py` | Partidos de la próxima jornada, % jugado y ligas extranjeras |
| `validar.py` | Prueba histórica |
| `build.py` | Genera `index.html` a partir de `plantilla.html` y `apuestas.js` |
| `comprobar.py` | Controles antes de publicar |
| `reducidas.json` | Combinaciones reducidas oficiales |

La acción **Actualizar datos** lo ejecuta todo los martes y viernes, o a mano desde la app o la pestaña Actions. Si `comprobar.py` encuentra algo raro (descarga incompleta, probabilidades imposibles, un cambio brusco), no publica nada y la web se queda como estaba.

Datos: [football-data.co.uk](https://football-data.co.uk/) y [quinielafutbol.info](https://www.quinielafutbol.info/) (no oficial).
