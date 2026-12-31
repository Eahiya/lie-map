import "@fontsource-variable/newsreader/opsz.css";
import "@fontsource-variable/public-sans";
import "@fontsource/ibm-plex-mono";
import "maplibre-gl/dist/maplibre-gl.css";
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "The Lie Map",
  description: "See when a debunked claim appeared in public news sources around the world.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
