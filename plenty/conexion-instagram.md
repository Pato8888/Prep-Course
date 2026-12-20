# Conexión del Instagram de Plenty

**20/12/2026: pasos 1 y 2 listos.** `list_instagram_accounts` muestra @plentyoficial (página "Plenty Colchones", 1.155 seguidores, 130 posts) y las otras 12 cuentas volvieron a leer bien. Falta el paso 3 (PUBLISH_ACCOUNTS), que necesita el OK de Pato.

## Historial (18/12/2026)

## Lo que encontré
- `list_instagram_accounts` (Toro Dashboard IG): Plenty no aparece. Además, **las 12 cuentas** (Duo0 incluida) dan error:
  "Error validating access token: The session has been invalidated because the user changed their password or Facebook has changed the session".
  O sea: el token de Meta se cayó para todos los clientes, no solo falta Plenty. Mientras no se regenere no se puede leer ni publicar en ninguna cuenta.
- En Meta Ads la página "Plenty Colchones" (id 1489527124233614) sí aparece con acceso de Toro.

## Paso 1 · Vincular el Instagram de Plenty a su página (Meta Business Suite)
1. En el celular, en la app de Instagram de Plenty: Perfil → ☰ → Configuración → "Tipo de cuenta y herramientas" → tiene que decir **Cuenta profesional (Empresa)**. Si dice personal, pasala a profesional (categoría: Tienda de colchones o similar).
2. En la computadora entrá a business.facebook.com con tu usuario de Facebook (el que administra la página "Plenty Colchones").
3. Arriba a la izquierda elegí la cuenta comercial donde está la página **Plenty Colchones**.
4. Andá a ⚙️ Configuración → Cuentas → **Cuentas de Instagram** → "Agregar" → "Conectar cuenta de Instagram".
5. Iniciá sesión con el usuario y la clave del Instagram de Plenty. Si te pide el código de verificación, lo manda Instagram al teléfono o mail de Plenty (lo tiene el cliente).
6. Cuando te pregunte a qué página vincularla, elegí **Plenty Colchones** y dale acceso completo.
7. Para confirmar: en la página de Facebook → Configuración → Cuentas vinculadas → tiene que figurar el Instagram de Plenty.

## Paso 2 · Regenerar el token (sirve para todos los clientes)
1. Abrí developers.facebook.com/tools/explorer.
2. Arriba a la derecha, en "Meta App", elegí **Reporte Semanal Clientes**.
3. En "Usuario o página" dejá **Token de acceso de usuario**.
4. En "Permisos" agregá estos 7: `pages_show_list`, `pages_read_engagement`, `business_management`, `instagram_basic`, `instagram_manage_insights`, `instagram_content_publish`, `instagram_manage_comments`.
5. Tocá **Generate Access Token**. En la ventana que se abre, en "Elegir páginas" marcá **todas** (las de siempre + Plenty Colchones) y en "Elegir cuentas de Instagram" marcá todas (incluida la de Plenty). Aceptá todo.
6. En la barra de consulta (donde dice `me?fields=id,name`) pegá:
   `me/accounts?fields=name,access_token,instagram_business_account{id,username}&limit=100`
   y tocá **Enviar**.
7. Revisá que en el resultado aparezca "Plenty Colchones" con `instagram_business_account` y su `username`. Si Plenty sale sin `instagram_business_account`, el paso 1 no quedó bien.
8. Copiá **todo** el resultado y pegalo en la página **/setup** del conector (ig-clientes-mcp.netlify.app/setup). No me lo pegues en el chat: tiene los tokens.
9. Avisame y lo verifico con `list_instagram_accounts`.

## Paso 3 · Habilitar publicación (solo con tu OK)
- Sumar el usuario de Plenty a `PUBLISH_ACCOUNTS` en Netlify (sitio "ig-clientes-mcp"), quedaría `_duo0,<usuario de plenty>`. Lo hago yo cuando me digas "dale" (o lo hacés vos en Netlify → Site configuration → Environment variables).
