/**
 * Krash Depot — Disparador automático en Google Apps Script (cada 15 minutos)
 *
 * Qué hace:
 *   1. Revisa la fecha de última modificación de PRECIOS_ACTUALIZADOS_KRASH.csv en Google Drive.
 *   2. Si el archivo cambió desde la última sincronización, dispara inmediatamente
 *      el workflow `auto-sync-catalog.yml` en GitHub Actions (sin esperar el cron de GitHub).
 *   3. Si el archivo NO cambió, no hace nada (0 consumo de minutos en GitHub).
 *
 * Instalación única (2 minutos):
 *   1. Abre https://script.google.com y crea un proyecto nuevo: "Krash Catalogo Auto-Sync".
 *   2. Pega todo este código en `Código.gs` y guarda (Ctrl+S).
 *   3. Crea un Fine-Grained Personal Access Token en GitHub:
 *      https://github.com/settings/personal-access-tokens/new
 *      - Repository access: Only select repositories -> Leojose18/CATALOGO-KRASH
 *      - Repository permissions -> Actions: Read and write
 *   4. En Google Apps Script ve a: Configuración del proyecto (engrane izquierdo) ->
 *      Propiedades de la secuencia de comandos -> Agregar propiedad:
 *        Propiedad: GITHUB_TOKEN
 *        Valor:     <tu token de GitHub>
 *   5. En el editor, selecciona la función `instalarDisparadorCada15Min` y haz clic en "Ejecutar"
 *      (acepta los permisos de Drive y URL externa una sola vez).
 *   6. (Opcional) Ejecuta `forzarSincronizacionAhora` para probar al instante.
 */

const CONFIG = {
  CSV_FILE_ID: "1nxitwE3crrP7XPcf4qvWBzlCPawWOunb", // PRECIOS_ACTUALIZADOS_KRASH.csv
  GITHUB_OWNER: "Leojose18",
  GITHUB_REPO: "CATALOGO-KRASH",
  WORKFLOW_FILE: "auto-sync-catalog.yml",
  BRANCH: "main",
  INTERVAL_MINUTES: 15,
};

/**
 * Función principal ejecutada automáticamente cada 15 minutos.
 * Solo dispara GitHub Actions si el CSV cambió en Google Drive.
 */
function verificarYDispararCatalogo() {
  const props = PropertiesService.getScriptProperties();
  const file = DriveApp.getFileById(CONFIG.CSV_FILE_ID);
  const currentUpdatedMs = String(file.getLastUpdated().getTime());
  const lastSyncedMs = props.getProperty("LAST_CSV_MODIFIED") || "";

  if (currentUpdatedMs === lastSyncedMs) {
    Logger.log("Sin cambios en PRECIOS_ACTUALIZADOS_KRASH.csv (última mod: " + file.getLastUpdated() + ").");
    return;
  }

  Logger.log("Cambio detectado en CSV (" + file.getLastUpdated() + "). Disparando GitHub Actions...");
  const ok = dispararWorkflowGitHub_();
  if (ok) {
    props.setProperty("LAST_CSV_MODIFIED", currentUpdatedMs);
    props.setProperty("LAST_DISPATCH_ISO", new Date().toISOString());
    Logger.log("Workflow disparado correctamente.");
  }
}

/**
 * Ejecuta esta función manualmente si deseas forzar una sincronización inmediata.
 */
function forzarSincronizacionAhora() {
  const props = PropertiesService.getScriptProperties();
  const file = DriveApp.getFileById(CONFIG.CSV_FILE_ID);
  const ok = dispararWorkflowGitHub_();
  if (ok) {
    props.setProperty("LAST_CSV_MODIFIED", String(file.getLastUpdated().getTime()));
    props.setProperty("LAST_DISPATCH_ISO", new Date().toISOString());
    Logger.log("Sincronización manual disparada correctamente.");
  }
}

/**
 * Ejecuta esta función UNA SOLA VEZ para instalar el disparador automático cada 15 minutos.
 */
function instalarDisparadorCada15Min() {
  // Eliminar disparadores previos de esta función para evitar duplicados
  const existing = ScriptApp.getProjectTriggers();
  for (let i = 0; i < existing.length; i++) {
    if (existing[i].getHandlerFunction() === "verificarYDispararCatalogo") {
      ScriptApp.deleteTrigger(existing[i]);
    }
  }

  ScriptApp.newTrigger("verificarYDispararCatalogo")
    .timeBased()
    .everyMinutes(CONFIG.INTERVAL_MINUTES)
    .create();

  Logger.log("Disparador instalado: revisará PRECIOS_ACTUALIZADOS_KRASH.csv cada " + CONFIG.INTERVAL_MINUTES + " minutos.");
}

/**
 * Llama a la API oficial de GitHub Actions (`workflow_dispatch`).
 */
function dispararWorkflowGitHub_() {
  const token = PropertiesService.getScriptProperties().getProperty("GITHUB_TOKEN");
  if (!token) {
    throw new Error(
      "Falta la propiedad GITHUB_TOKEN en Configuración del proyecto -> Propiedades de la secuencia de comandos."
    );
  }

  const url =
    "https://api.github.com/repos/" +
    CONFIG.GITHUB_OWNER +
    "/" +
    CONFIG.GITHUB_REPO +
    "/actions/workflows/" +
    CONFIG.WORKFLOW_FILE +
    "/dispatches";

  const resp = UrlFetchApp.fetch(url, {
    method: "post",
    contentType: "application/json",
    headers: {
      Authorization: "Bearer " + token.trim(),
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
    },
    payload: JSON.stringify({ ref: CONFIG.BRANCH }),
    muteHttpExceptions: true,
  });

  const code = resp.getResponseCode();
  if (code === 204) {
    return true;
  }
  Logger.log("Error al disparar GitHub Actions (HTTP " + code + "): " + resp.getContentText());
  return false;
}
