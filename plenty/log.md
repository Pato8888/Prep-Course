# Log Plenty

| fecha | qué | estado |
|---|---|---|
| 2026-12-18 | Verificación conexión IG: Plenty sin IG vinculado; token caído para las 12 cuentas | esperando pasos 1 y 2 |
| 2026-12-18 | Etapa 1 borrador (marca.md) | reemplazado |
| 2026-12-20 | Etapa 1 con datos de plenty.com.ar, IG @plentyoficial, logo y colores | esperando OK y respuestas |
| 2026-12-20 | IG conectado: @plentyoficial aparece en Toro Dashboard; token OK para todas las cuentas | falta PUBLISH_ACCOUNTS (con OK) |
| 2026-12-20 | Etapa 1 aprobada por Pato | OK |
| 2026-12-20 | Etapa 2 catálogo Drive (523 fotos, 0 videos) + etapa 3 auditoría (0 posts en 90 días, último 11/3/2026) | esperando OK |
| 20/12 | Etapa 4: dirección creativa completa (doc + plenty/direccion-creativa.md), enviada para aprobar |
| 20/12 | Etapa 4 aprobada. Etapa 5: guiones de los 10 Reels del piloto (piloto/guiones.md), enviados para aprobar |
| 20/12 | Guiones aprobados. Sumados ajustes y variantes del chat de contenido orgánico (sin showroom, cierre fábrica desde 1975). Arranca el render |
| 20/12 | Render de los 10 Reels (piloto/videos), voz Pablo (Córdoba) de ElevenLabs, música generada con ElevenLabs, hoja de vistas enviada para aprobar |
| 20/12 | Feedback: los 10 Reels del piloto quedaron aburridos. No aprobados. Pausa hasta retomar |
| 20/12 | Piloto v2 en el estilo de los carruseles de fiestas (comunicado, último momento, POV, starter pack, detective, contador, diccionario, checklist). 10 Reels en plenty/piloto/v2, enviados para aprobar. Criterios: sin Córdoba, sin showroom, CTA link en bio, sin hashtags |
| 20/12 | Piloto v2 corregido según feedback: V01 in memoriam con retratos, V02 nuevo hook "el agujerito", V04 "intentos fallidos", fotos con ropa de cama (edición IA de fotos reales de la web) en V01, V05, V06, V07 y V10, músicas sin repetir. Enviado para aprobar |
| 22/12 | Piloto v2 aprobado. Cargados en el programador de ig-clientes-mcp (commit a1242fc en main) como Reels de prueba con pase automático: 23/12 de 08:30 a 22:00, uno cada 1,5 h. Precio Marino verificado hoy ($660.898). El programador está PAUSADO (SCHEDULER_PAUSED): no sale nada hasta que se despause |
| 22/12 13:05 | Con OK de la usuaria: borrada SCHEDULER_PAUSED en Netlify y sitio republicado. El programador corrió: historia 22-h1 publicada; 21-h1, 21-volvimos y 21-h2 quedaron vencidas. Reels de prueba pendientes para el 23/12. Chequeo programado 23/12 08:50 |
| 22/12 13:30 | Usuaria: avanzar únicamente con los 10 Reels de prueba desde el 23/12 a la mañana. Frenadas (pausada: true en el JSON) las 13 publicaciones de fiestas que quedaban; no se reprograma VOLVIMOS. Activos solo los 10 Reels del 23/12 |
| 23/12 08:50 | Chequeo: prueba-V02-agujerito publicado sin errores https://www.instagram.com/reel/DhShkhtTcGf/ . Los otros 9 siguen pendientes en horario |
| 27/12 01:30 | Métricas 72 h no disponibles: el sitio ig-clientes-mcp de Netlify responde 503 "usage_exceeded" (se agotó el uso del plan de Netlify). Cae el conector Toro Dashboard IG y el programador. Avisado a la usuaria |
| 28/12 | Métricas 72 h: 8 Reels de prueba publicados, 0 a 37 vistas, ningún motor. V10 y V09 vencidos por la caída de Netlify. Ver piloto/v2/metricas-72h.md |
| 29/12 16:10 | Usuaria: seguir con Reels de prueba. Reprogramados V10 (29/12 20:00) y V09 (30/12 20:00) como prueba, pero frenados (pausada) porque el token de Plenty perdió acceso a la cuenta de IG (GraphMethodException, solo Plenty falla). Falta reconectar en /setup |
| 30/12 16:45 | Token de Plenty reconectado (puede publicar). Liberados: V10 30/12 20:00 y V09 31/12 11:00, como Reels de prueba. Chequeo programado 30/12 20:15 |
| 30/12 20:15 | Chequeo: prueba2-V10-sin-chamuyo publicado https://www.instagram.com/reel/DhlyGw4JfiF/ . V09 pendiente 31/12 11:00 |
