import { createHash } from "crypto";

export function hashAgentToken(token: string): string {
  return createHash("sha256").update(token.trim(), "utf8").digest("hex");
}