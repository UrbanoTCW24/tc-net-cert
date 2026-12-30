import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "TC-LAB Fleet Central",
  description: "Administración centralizada de estaciones TC-NET-CERT",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <body>{children}</body>
    </html>
  );
}