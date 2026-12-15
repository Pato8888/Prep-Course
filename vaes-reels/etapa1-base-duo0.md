# Etapa 1 · Qué hay de la base Duo0 (para reutilizar en VAES)

Dónde está: repo Pato8888/Prep-Course, rama `claude/charming-hawking-16313n` (no está en main).
Repo `toro-contenido`: no existe entre los repos accesibles.

## Piezas reutilizables
1. Reglas de trabajo (`Videos con Claude/CLAUDE.md`): video vertical 1080x1920, storyboard antes de renderizar, correcciones en lenguaje simple, nunca tocar los crudos.
2. Skill de estilo (`.claude/skills/mi-estilo/SKILL.md`): paleta, tipografía Montserrat, zona segura de texto, hook en los primeros 3 s, placa final con logo, audio a -14 LUFS, dos formatos (A explicado con voz en off / B humor con música).
3. Ficha de marca (`duo0-audio/voice.md`): quiénes son, cómo suenan, posiciones, pruebas con datos, off limits, CTA con palabra clave.
4. Fábrica de videos (`lote*/specs.json` + `build.py`): cada Reel es una ficha (hook, texto del medio, remate, tomas, música) y el script arma el MP4 con ffmpeg.
5. Publicación (`publicar.py` + conector ig-clientes-mcp): Reel de prueba con pase automático; hoy solo habilitado para @_duo0.
6. Plan con datos (`PLAN-SEMANA.md` + `log.md`): 10 Reels de prueba por día, mezcla "motores ganadores" + exploración, se reajusta cada noche con las métricas.
7. Voz en off ElevenLabs (voz Argie) y clips con Higgsfield solo a partir de fotos reales.

También existe `plenty-maquina` (rama claude/plenty-colchones-sistema-6wz3on): versión automática que busca reels virales del nicho, escribe guiones, genera voz y deja todo para aprobar.

## Qué cambia para VAES
- Duo0 es humor/meme; VAES necesita Reels EDUCATIVOS: conviene el formato A (explicado con voz en off + subtítulos) como base.
- Falta: ficha de marca VAES (voice.md), paleta/logo, material de video propio (propiedades, equipo), y habilitar @vaespropiedades en el conector de publicación.
