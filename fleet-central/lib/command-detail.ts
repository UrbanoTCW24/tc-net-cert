/** Explica en texto por qué una orden falló o no avanza, a partir de lo que devolvió el agente. */
export type CommandForDetail = {
  status: string;
  error_message?: string;
  created_at: string;
  result?: Record<string, unknown> | null;
};

/** El agente consulta cada ~2 min y el lease dura 5: más de 10 min sin cerrar es un atasco. */
const STUCK_MINUTES = 10;

const text = (value: unknown) => (typeof value === "string" ? value.trim() : "");

export function commandSummary(cmd: CommandForDetail, now = Date.now()): string {
  const error = text(cmd.error_message);
  if (error) return error;
  if (cmd.status === "leased" || cmd.status === "pending") {
    const minutes = Math.floor((now - Date.parse(cmd.created_at)) / 60000);
    if (minutes >= STUCK_MINUTES) return `Sin respuesta del agente (${minutes} min desde que se creó)`;
  }
  return "";
}

export function commandDetail(cmd: CommandForDetail): string {
  // Una orden completada sin error no necesita explicación.
  if (cmd.status !== "failed" && cmd.status !== "deferred" && !text(cmd.error_message)) return "";
  const r = cmd.result || {};
  const stdout = text(r.stdout_tail);
  const stderr = text(r.stderr_tail);
  const lines: string[] = [];

  if (text(cmd.error_message).length > 72) lines.push(text(cmd.error_message));
  if (typeof r.exit_code === "number") {
    const silent = !stdout && !stderr ? ", sin ninguna salida" : "";
    lines.push(`Código de salida: ${r.exit_code}${silent}`);
  }
  for (const key of ["errors", "telemetry_errors"]) {
    const list = r[key];
    if (Array.isArray(list)) lines.push(...list.map((item) => `• ${String(item)}`));
  }
  if (stderr) lines.push(`Errores del script:\n${stderr}`);
  if (stdout) lines.push(`Salida del script:\n${stdout}`);
  if (text(r.raw)) lines.push(`Respuesta sin formato válido:\n${text(r.raw)}`);
  return lines.join("\n");
}
