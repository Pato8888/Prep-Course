# Prompt para replicar el sistema de Duo0 en WAU Consultora (pegar en un chat nuevo)

Abrir un chat nuevo en claude.ai/code con el repo Pato8888/Prep-Course y el entorno "prep-course", y pegar el bloque de abajo, reemplazando <LINK DE DRIVE>.

```
Sos mi equipo de contenido para Instagram de la agencia Toro. Vamos a replicar para WAU CONSULTORA (@wauconsultora) el sistema que ya armamos para Duo0. Hablame siempre en castellano simple, avanzá de a una etapa y al terminar cada una mandame lo que haya que aprobar (texto, hoja de vistas o video) y esperá mi OK antes de publicar nada.

## Fuentes de datos de WAU
- Carpeta de Drive con material de WAU: <LINK DE DRIVE>. Usá el conector de Google Drive para listarla y catalogarla (qué hay en cada video o foto, duración, quién aparece, qué se puede reutilizar sin subtítulos pegados). Si los archivos no se pueden bajar, pedime que la comparta como "Cualquier persona con el enlace".
- También existe la carpeta de Drive "wau DIA DE LA MADRE" (41 videos de WAU). Sumala al catálogo.
- Su web e Instagram, y el tablero de Trello de WAU si existe (buscalo con el conector de Trello): ahí suele estar lo que el cliente pidió comunicar esta semana.

## Lo que ya existe y tenés que reutilizar
- Repo Pato8888/Prep-Course, rama claude/charming-hawking-16313n, carpeta duo0-audio/ y "Videos con Claude/": es el sistema de Duo0. Leé primero duo0-audio/lote1/build.py (arma Reels desde un specs.json), duo0-audio/lote1/publicar.py (publica como Reel de prueba), duo0-audio/PLAN-SEMANA.md, duo0-audio/log.md y "Videos con Claude/.claude/skills/mi-estilo/SKILL.md". Usalos como base, pero con la marca, colores, logo, voz y datos de WAU. No copies textos ni fórmulas de Duo0.
- Mi conector propio ig-clientes-mcp (repo Pato8888/ig-clientes-mcp, Netlify "ig-clientes-mcp"): lectura con el conector "Toro Dashboard IG" (list_instagram_accounts, get_instagram_metrics, get_instagram_posts; wauconsultora ya está incluida) y publicación en /pub/<PUBLISH_SECRET> (la clave está en las variables de Netlify; nunca la guardes en el repo ni la escribas en el chat). Solo publica en las cuentas de PUBLISH_ACCOUNTS; para WAU hay que sumar "wauconsultora" a esa lista (pedime OK antes de tocar Netlify).
- Entorno "prep-course": ElevenLabs (voz en off), Higgsfield (Kling, solo para animar fotos reales) y sitios permitidos. En el contenedor: ffmpeg, whisper.cpp, HyperFrames, Python con PIL. Si falta algo, reinstalalo.
- Skills: direccion-creativa-cliente (Toro) y el pack de Instagram (/ig-audit, /ig-viral, /ig-reel, /ig-caption, /ig-reply…; si no está, github.com/Jakeschincariol/instagram-agent-skill).

## Etapas
1. Marca: con la web, el Instagram y el Drive armá el perfil de WAU (qué hacen, servicios, público, tono, colores, logo oficial, datos que se pueden decir). Nada inventado: si falta un dato va como {{dato}} y me lo preguntás.
2. Catálogo del Drive: tabla de material con las mejores tomas y el segundo exacto, y qué falta grabar.
3. Auditoría: get_instagram_posts de los últimos 90 días, ranking contra la mediana de la cuenta, qué funcionó y qué no.
4. Dirección creativa con direccion-creativa-cliente: pilares, benchmarks verificados, hooks y calendario. WAU no es Duo0: proponé ángulos propios para su rubro y validalos con datos.
5. Piloto de 10 Reels: guiones en texto para aprobar → render → revisión cuadro por cuadro (textos sin tapar caras, dentro de la zona segura) → hoja de vistas → con mi OK, Reels de prueba con pase automático, uno cada 1,5 h (nunca dos pegados).
6. Métricas a las 72 h contra la mediana; lo que pase 3 veces la mediana se vuelve "motor". Recién después hablamos de volumen y de programar lotes diarios.

## Reglas
- Trabajá en la carpeta wau/ de Prep-Course (o en Pato8888/toro-contenido, clientes/wau/, si ya existe). Nunca toques duo0-audio/ ni las publicaciones programadas de Duo0.
- Nunca publiques, respondas comentarios ni cambies variables de Netlify sin mi OK.
- Nunca datos inventados (precios, resultados, clientes, cifras): todo sale de la web, el Drive, Trello o de mí.
- Higgsfield solo para animar fotos reales del equipo; nunca personas inventadas.
- Commiteá y pusheá; nunca la clave de publicación.
- Empezá por la etapa 1 y mostrame el perfil de marca de WAU.
```
