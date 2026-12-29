# Control de Tienda Perfecta

Dashboard en Python y Streamlit para controlar las visitas a tiendas y la calidad de ejecución en el punto de venta. Muestra qué tiendas faltan visitar, cómo avanza cada supervisor y qué locales necesitan atención.

> **Datos ficticios.** Las tiendas, cadenas y personas de este proyecto son inventadas.

![Resumen del dashboard](img/resumen.png)

![Detalle por tienda](img/detalle.png)

## Qué permite hacer

- Ver la cobertura, las visitas pendientes y la nota promedio, comparadas con la semana anterior
- Seguir la evolución semanal por región
- Comparar el avance de cada supervisor
- Encontrar las tiendas con menor nota y descargar el detalle en CSV
- Analizar archivos propios (CSV o Excel) sin guardarlos en disco

## Cómo se clasifica una tienda

| Categoría | Nota |
|---|---|
| Tienda Perfecta | 80 a más |
| En desarrollo | 60 a menos de 80 |
| Con oportunidad | Más de 0 y menos de 60 |
| Sin visita | Sin evaluación en la semana |

## Cómo ejecutarlo

Necesitas Python 3.10 o superior.

```bash
git clone https://github.com/will-28285/control-tienda-perfecta.git
cd control-tienda-perfecta
pip install -r requirements.txt
streamlit run app.py
```

Se abre en el navegador con los datos de demostración.

## Usar tus propios archivos

| Archivo | Columnas necesarias |
|---|---|
| Maestra de tiendas | `codigo`, `tienda`, `cadena`, `region`, `supervisor` |
| Evaluaciones | `semana`, `codigo`, `cadena`, `nota` |

La nota puede venir como `85%`, `85,5` o `0.85`. Si falta una columna, la app indica cuál es.

## Decisiones técnicas

- **Las tiendas sin visita también cuentan.** Se cruza cada tienda con cada semana, para que las pendientes aparezcan aunque no estén en el archivo de evaluaciones.
- **Códigos repetidos entre cadenas.** Dos cadenas pueden usar el mismo número de local, así que se arma una clave única por tienda.
- **La región sale de la maestra**, no de una lista de nombres en el código. Así, un supervisor nuevo se ubica bien sin cambiar el programa.
- **Cálculos separados de la pantalla.** `procesamiento.py` no depende de Streamlit y tiene pruebas automáticas.

## Estructura

```
├── app.py                  # Pantalla y gráficos
├── procesamiento.py        # Lectura, validación y cálculos
├── generar_datos_demo.py   # Crea los datos ficticios
├── datos_demo/             # Datos de demostración
├── tests/                  # Pruebas automáticas
└── requirements.txt
```

Para ejecutar las pruebas:

```bash
pip install -r requirements-dev.txt
pytest
```

## Tecnologías

Python · Streamlit · pandas · Plotly · pytest

## Autor

**William Yaranga Paquiyauri**

Desarrollado con apoyo de herramientas de IA.
