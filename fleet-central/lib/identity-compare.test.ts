import { analyzeIdentity } from "./identity-compare";

describe("analyzeIdentity", () => {
  it("flags hostname clone with different fingerprints", () => {
    const { findings } = analyzeIdentity({
      "LAB-005": {
        hostname: "lab-005-HP",
        install_fingerprint: "aaa",
        station_code: "LAB-005",
      },
      "LAB-006": {
        hostname: "lab-005-HP",
        install_fingerprint: "bbb",
        station_code: "LAB-006",
        tool_number: "TOOL-002",
      },
    });
    expect(findings.some((f) => f.code === "hostname_clone_different_fingerprint")).toBe(true);
  });
});