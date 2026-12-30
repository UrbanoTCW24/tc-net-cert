const ALLOWED = [
  "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/",
  "https://github.com/UrbanoTCW24/tc-net-cert/",
];

export async function loadFleetManifest(url: string): Promise<Record<string, string>> {
  if (!url.startsWith("https://")) throw new Error("HTTPS requerido");
  if (!ALLOWED.some((p) => url.startsWith(p))) throw new Error("origen no permitido");
  const bust =
    url.includes("raw.githubusercontent.com") && !url.includes("?")
      ? `${url}?ref=${Date.now()}`
      : url;
  const res = await fetch(bust, { cache: "no-store" });
  if (!res.ok) throw new Error(`manifest HTTP ${res.status}`);
  const data = await res.json();
  const version = String(data.version || "");
  const whlUrl = String(data.url || "");
  const sha256 = String(data.sha256 || "").toLowerCase();
  if (!version || !whlUrl || sha256.length !== 64) throw new Error("manifest incompleto");
  return {
    version,
    url: whlUrl,
    sha256,
    manifest_url: url,
    wheel: String(data.wheel || `tc_net_cert-${version}-py3-none-any.whl`),
  };
}