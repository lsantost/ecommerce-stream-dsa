# Real-Time E-Commerce Stream Processing with Advanced Data Structures

## Integrantes
- Luis Alberto Santos Tito <luis.santos@utec.edu.pe>
- Niel Lincoln Clemente Martinez <niel.clemente@utec.edu.pe>
- Yemar Gustavo Puma Huamán <yemar.puma@utec.edu.pe>

## Descripción
Este proyecto desarrolla un sistema inteligente de procesamiento de streams en tiempo real para un escenario de comercio electrónico (Opción B: tipo Amazon / Mercado Libre). El sistema procesa eventos como búsquedas, vistas de productos, agregados al carrito, compras, devoluciones y reviews, y resuelve en línea problemas de priorización, búsqueda ultra-rápida, detección de fraude, ranking Top-N y autocompletado. El enfoque del proyecto está en demostrar el uso correcto de estructuras de datos avanzadas, su impacto empírico en tiempo y memoria, y los trade-offs entre soluciones exactas y aproximadas. :contentReference[oaicite:0]{index=0}

## Objetivos del proyecto
- Procesar órdenes con prioridad en tiempo real.
- Soportar búsqueda exacta rápida por SKU, nombre y categoría.
- Detectar duplicados y patrones sospechosos de fraude.
- Mantener Top-N de productos más vendidos por categoría.
- Generar autocompletado ponderado dinámicamente.
- Evaluar experimentalmente complejidad empírica, memoria y trade-offs. :contentReference[oaicite:1]{index=1}

## Escenario elegido
**Opción B: Sistema de Comercio Electrónico**

### Requisitos funcionales cubiertos
1. Sistema de procesamiento de órdenes
   - express: prioridad alta
   - standard: prioridad media
   - scheduled: prioridad baja

2. Índice de productos para búsqueda rápida
   - búsqueda por SKU, nombre y categoría
   - objetivo de tiempo cercano a O(1) para acceso exacto

3. Detección de fraude en tiempo real
   - misma tarjeta, múltiples intentos
   - ventana temporal deslizante

4. Top-N productos más vendidos por categoría
   - actualización incremental eficiente
   - ranking en tiempo real

5. Autocompletado de búsqueda de productos
   - sugerencias ponderadas por popularidad/ventas
   - actualización dinámica de pesos :contentReference[oaicite:2]{index=2}

## Estructuras avanzadas implementadas
1. **Cuckoo Hashing**
   - Rol: índice exacto para búsqueda por SKU, nombre exacto normalizado y categoría.
   - Valor: acceso hash-based de tipo O(1) esperado para consultas exactas.

2. **Trie**
   - Rol: autocompletado de nombres de productos por prefijo.
   - Valor: búsqueda de prefijos más natural y eficiente que un escaneo completo del catálogo.

3. **Bloom Filter**
   - Rol: prefiltro probabilístico para detección de duplicados.
   - Valor: menor consumo de memoria que un set exacto, a cambio de una pequeña tasa de falsos positivos.

4. **Count-Min Sketch**
   - Rol: estimación aproximada de frecuencias en streams.
   - Valor: memoria acotada para analítica de popularidad y apoyo al tracking en tiempo real. :contentReference[oaicite:3]{index=3}

## Otras estructuras de soporte
- Heap / Priority Queue
- Deque
- Diccionarios hash
- LRU Cache
- Exact counters por categoría
- Métricas en memoria para demo y análisis

## Arquitectura general
El sistema está diseñado como un pipeline orientado a eventos:

1. Generación o carga de eventos desde CSV
2. Replay del stream
3. Detección de duplicados
4. Enrutamiento central del evento
5. Actualización de múltiples servicios:
   - procesamiento de órdenes
   - detección de fraude
   - Top-N tracker
   - autocompletado
   - búsqueda con caché
   - métricas

## Estructura del proyecto
```text
ecommerce-stream-dsa/
├── data/
├── reports/
│   └── figures/
├── scripts/
├── src/
│   └── ecommerce_stream/
├── tests/
├── README.md
└── requirements.txt