# Quiniela estadística

Web para el móvil que calcula la probabilidad de 1, X y 2, recomienda una apuesta según el gasto y estima el pleno al 15: <https://naramsin24.github.io/Quiniela/>

**Lo normal en la quiniela es perder dinero.**

## De dónde salen los pronósticos

- **Con cuotas**, de las cuotas medias de las casas de apuestas, quitando su margen sin infravalorar al favorito.
- **Las cuotas** son las de última hora de [The Odds API](https://the-odds-api.com/), que cubre también Champions, Copa y selecciones, y si no las hay, las de football-data. Cuanto más cerca del partido, mejor predicen: en 6.275 partidos, las de cierre fallan menos que las del viernes.
- **Sin cuotas**, de un modelo de goles: dos regresiones de Poisson (goles del local y del visitante) con la corrección de Dixon-Coles. Las variables son la diferencia de Elo, la división, el descanso y las medias recientes de goles, goles esperados, tiros a puerta, córners y puntos, en total, en casa o fuera y en los últimos cinco partidos. En las seis últimas jornadas de liga cuenta también si un equipo se juega algo (descenso, Europa o ascenso) y el otro no.

Se probó a mezclar las cuotas con el modelo y a usar *gradient boosting*, Pi-Ratings, ataque y defensa por equipo, un modelo por división o calibración posterior: ninguna mejoró de forma apreciable.

## Copa y eliminatorias

En La Quiniela cuenta el resultado con la prórroga, sin los penaltis ([norma 39.ª](https://www.boe.es/boe/dias/2005/07/27/pdfs/A26604-26621.pdf)). Por eso en una eliminatoria a partido único casi no hay empates: en 611 de Copa del Rey (2020-2025), un 23 % a los 90 minutos y solo un 10 % al final. Las cuotas y el modelo son a 90 minutos, así que en esos partidos la app suma la prórroga: media hora en la que se marca un 15 % más rápido que en el resto del partido, con lo que sigue empatado el 48 % (en 430 prórrogas reales, el 47 %). En las vueltas de una eliminatoria solo se suma si el global queda igualado.

Además, Primera y Segunda solo se cruzan en la Copa, y el modelo, que aprende de las ligas, los igualaba demasiado. Se corrigen los goles esperados: un 22 % más para el de Primera y un 18 % menos para el de Segunda.

En 104 eliminatorias reales entre equipos de Primera y Segunda, sin cuotas:

| | Antes | Con las dos correcciones |
|---|---|---|
| Sale uno de los dos signos más probables | 81 % | 90 % |
| Sale el signo más probable | 56 % | 59 % |
| Empates previstos (hubo un 10 %) | 29 % | 14 % |
| Error (log-loss) | 0,958 | 0,809 |

`copas.py` decide qué partidos pueden tener prórroga. Con la clave de The Odds API, la competición viene con las cuotas. Sin ella se deduce de los equipos, de las jornadas anteriores (ahí está la ida) y de las semanas de Copa, que se apuntan en ese archivo cada temporada. Probado con las jornadas de 2025-26 y 2026-27: ningún partido de Liga marcado por error en 836.

Resultados de Copa: [openfootball](https://github.com/openfootball) (dominio público).

## Cuánto acierta

`metricas.json` guarda el resultado de la prueba histórica y la app lo muestra en «¿Cuánto acierta?». Se recalcula en cada actualización: cada temporada desde 2012-13 se pronostica con un modelo que solo ha visto partidos anteriores. Incluye acierto, Brier, log-loss, RPS y calibración, por división y por temporada.

Para repetirla (Python 3.12):

    pip install -r requirements.txt
    python build.py        # descarga los datos, repite la prueba y genera la web
    python validar.py      # repite solo la prueba y muestra la tabla completa
    python validar.py partidos.csv   # y guarda además el pronóstico de cada partido

## Qué apuesta recomienda

Compara apuestas múltiples, las reducidas oficiales y **columnas a medida**: apuestas sencillas elegidas una a una para que, juntas, lleguen a 11 aciertos lo más a menudo posible y, con la mitad de peso, cobren al menos lo jugado. Empiezan todas en los favoritos y cada una se cambia por su mejor vecina mientras aporte algo que las demás no cubren. Hasta 32 columnas (24 €), 8 por boleto. En «Mejor premio» se afinan pensando solo en recuperar lo jugado: con 12 €, de 9,9 a 11,6 de cada 100 jornadas.

Al acertar más, la estrella va a la apuesta que más veces llega a 11 (entre casi iguales, a la más barata); en «Mejor premio», a la que más recupera. Cada apuesta lleva etiquetas cuando gana a las demás en algo y dice cuánto vuelve de media por euro, sin el pleno al 15 ni los botes: los premios de 14 se calculan exactos y el resto, simulando.

En «Acertar más», frente a la mejor sencilla, múltiple o reducida por el mismo dinero, de cada 100 jornadas (cálculo exacto en 56 jornadas, si las cuotas aciertan):

| Gasto | 10 o más aciertos | 11 o más | Recuperas lo jugado |
|---|---|---|---|
| 6 € | de 28,1 a 30,5 | de 11,6 a 12,4 | de 9,0 a 9,9 |
| 12 € | de 35,7 a 41,1 | de 16,0 a 18,2 | de 8,7 a 10,0 |
| 18 € | de 41,5 a 48,0 | de 19,9 a 22,4 | de 8,8 a 9,7 |

A la larga se sigue perdiendo dinero: vuelve alrededor de la mitad de lo jugado.

**Premios estimados.** Salen de cuánta gente acertaría lo mismo según los % jugados. No todos juegan igual: se supone que un 62 % reparte algo más los signos y un 38 % va más a los favoritos. Esos valores se ajustaron con los acertantes reales de 18 jornadas de 2026-27 y bajan el error un 30 % en jornadas no usadas para el ajuste.

## Código QR para sellar

Cada boleto se puede ver como código QR para que lo escaneen en la administración, sin marcar las columnas a mano, como hacen los boletos digitales de la app oficial. `qr.js` lo genera en el propio móvil con el mismo texto que usan otros conversores: `P=3;W=0;.1=1X21X21X21X21X:1-M.2=…;`, hasta 8 columnas por código y el pleno al 15 en la primera. No es una función oficial: la primera vez conviene probar con 1,50 € y siempre hay que comprobar el resguardo. Cuando empieza la jornada el código deja de salir, porque se jugaría la siguiente.

## ¿Buena jornada para jugar?

La probabilidad de recuperar lo jugado cambia mucho de una jornada a otra. La app la calcula con la apuesta recomendada para 12 € y la clasifica como buena (8 % o más), normal o floja (menos del 6 %). En 18 jornadas reales de 2026-27, en el mejor tercio vuelven unos 57 céntimos por euro y en el peor 39. Las mejores no son las más fáciles: cuando ganan todos los favoritos hay muchos acertantes y el premio es mínimo. El historial guarda el aviso de cada jornada para comprobar si acierta.

## Historial real

Antes de cada jornada, `historial.json` guarda el pronóstico, la apuesta que recomienda la app para 12 € y las de cada tipo, para comparar cuál devuelve más. Cuando se ha jugado, se compara con el resultado y los premios oficiales, y la app lo muestra en «Historial real». Una vez empezado el primer partido, lo guardado no se puede cambiar: `comprobar.py` lo vigila y el historial de cambios del repositorio deja la fecha.

## Avisos en el móvil

La app puede avisar de cada jornada: cuándo sale, la tarde antes de que cierre (y si es buena, normal o floja) y cuántos aciertos tuvo la apuesta recomendada. Por la mañana solo avisa de lo que cierra ese mismo día. Se envían después de cada actualización y cada tarde.

Se activan en ⚙︎ > «Activar avisos». En el iPhone solo funcionan si la app está en la pantalla de inicio. La primera vez, la app da un código para guardarlo en Settings > Secrets and variables > Actions con el nombre `AVISOS`. Después llega un aviso de prueba.

- El código son dos claves privadas creadas en el móvil: una firma los avisos y la otra descifra la dirección a la que se mandan. No pasan por ningún otro sitio.
- Esa dirección se guarda cifrada en `avisos.json`, junto a lo que ya se ha avisado, para no repetirlo.
- Si el iPhone da de baja los avisos, la app se vuelve a apuntar sola al abrirla.
- Si se cambia o se borra el secreto, hay que activarlos otra vez.

## Coeficiente de valor

Bajo cada signo, cuando se conocen los % de la gente, aparece la probabilidad del signo dividida entre lo que lo juega la gente. Con ▲ (1,2 o más) la gente lo juega menos de lo que vale y, si sale, hay menos acertantes a repartir. Con ▼ (0,85 o menos), más. No indica que el signo sea más probable. Solo se destaca en signos con un 15 % de probabilidad o más, porque en los muy improbables la estimación es poco fiable.

## Apuestas de valor

La pestaña «Apuestas» mira LaLiga, Premier, Bundesliga y Ligue 1. La app no apuesta ni entra en ninguna casa: da a cada resultado una **cuota mínima** para compararla a mano.

**Reglas.** Hay dos referencias, las dos sin margen: Pinnacle y la media de las demás casas (al menos cuatro). La mínima está un 2 % por encima de la cuota justa de Pinnacle y un 1 % por encima de la de la media; vale la mayor. Es señal cuando alguna casa la paga y el resultado tiene al menos un 25 % de probabilidad. Una cuota vista hace más de 30 minutos no cuenta: Pinnacle cerró su API pública en 2025 y su precio puede llegar con retraso.

**Por qué dos referencias.** En la prueba histórica, las señales de Pinnacle que la media no confirmaba perdían dinero en las dos épocas (2012-19 y 2019-26).

| `python estudio.py` | Apuestas | Rendimiento |
|---|---|---|
| La mejor de varias casas, 2012-19 | 2.656 | +8,3 % ± 4,5 |
| La mejor de varias casas, 2019-26 | 1.407 | +3,5 % ± 6,7 |
| Bet365 sola, 2019-26 | 16 | muy pocas |
| Bwin sola, 2019-26 | 24 | muy pocas |

Desde 2019 la ganancia no se distingue de la suerte: no está demostrado que hoy se gane dinero. Con una sola casa casi nunca hay apuesta.

**Cómo se mide.** `valor.py` lee las cuotas una vez al día (acción **Apuestas de valor**) y guarda cada señal en `valor_historial.json`. En los 100 minutos anteriores a cada partido con señal, la acción **Segunda lectura** vuelve a leer las cuotas y se compara la mínima con la probabilidad de ese momento. Una señal sin segunda lectura no cuenta. El balance en dinero también se guarda, pero harían falta unas 16.000 apuestas para confirmar con él una ventaja del 2 %. Si cambian las reglas (`REGLA`), las señales anteriores dejan de contar en el resumen.

**Combinadas.** «De señales»: el doble y el triple con las señales más probables de partidos distintos; solo salen si hay al menos dos. «Del día»: tres partidos del primer día que tenga tres, con el resultado más probable de cada uno; es por diversión, no es señal y a la larga pierde. La diaria avisa de las señales nuevas y, aparte, de la combinada del día.

Gasta como mucho 8 créditos al día más 1 o 2 por segunda lectura, y la lectura diaria deja 120 al mes para la quiniela. Necesita el secreto `ODDS_API_KEY`.

## Archivos

| Archivo | Qué hace |
|---|---|
| `modelo.py` | Datos, variables, modelo de goles y cuotas. Lo usan la app y la prueba |
| `jornada.py` | Partidos de la próxima jornada, % jugado y ligas extranjeras |
| `cuotas.py` | Cuotas de última hora de los partidos de la jornada (The Odds API) |
| `valor.py`, `valor.js`, `estudio.py` | Apuestas de valor: señales, pestaña de la app y prueba histórica |
| `copas.py` | Qué partidos pueden tener prórroga |
| `validar.py` | Prueba histórica |
| `historial.py`, `apostar.js` | Historial real: guarda cada jornada y la compara con el resultado |
| `avisos.py`, `avisos.js` | Avisos en el móvil: cuáles tocan y cómo se envían; pantalla para activarlos |
| `sw.js`, `manifest.webmanifest` | Lo que pide el móvil para instalar la app y recibir avisos |
| `build.py` | Genera `index.html` a partir de `plantilla.html`, `apuestas.js`, `qr.js` y `avisos.js` |
| `comprobar.py` | Controles antes de publicar |
| `reducidas.json` | Combinaciones reducidas oficiales |

La acción **Actualizar datos** lo ejecuta todo cada mañana y los martes y viernes por la tarde, o a mano desde la app o la pestaña Actions. Las temporadas terminadas se guardan en la caché de GitHub y solo se descarga la actual. Si `comprobar.py` encuentra algo raro (descarga incompleta, probabilidades imposibles, un cambio brusco, un historial alterado), no publica nada y la web se queda como estaba. La acción **Avisos** va aparte: si falla, no afecta a los datos.

### Clave de las cuotas

Es opcional. Se crea gratis en [the-odds-api.com](https://the-odds-api.com/) y se guarda en Settings > Secrets and variables > Actions con el nombre `ODDS_API_KEY`. No aparece en la web ni en el código. Cada actualización gasta entre 2 y 5 créditos de los 500 al mes.

Datos: [football-data.co.uk](https://football-data.co.uk/) y [quinielafutbol.info](https://www.quinielafutbol.info/) (no oficial).
