import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "TC-LAB Fleet Central",
  description: "Administración centralizada de estaciones TC-NET-CERT",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <body style={{ margin: 0, background: "#f0f4f8" }}>{children}</body>
    </html>
  );
}