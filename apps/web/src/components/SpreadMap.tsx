"use client";

import { ScatterplotLayer } from "@deck.gl/layers";
import { MapLibreOverlay } from "@deck.gl/maplibre";
import { Map as MapLibre, NavigationControl, setWorkerUrl } from "maplibre-gl";
import { useEffect, useRef, useState } from "react";
import type { Country } from "@/lib/investigation";
import type { Rgb } from "@/lib/stance";
import { HOUR, type CountryState } from "@/lib/timeline";

/** Timeline time a country's first pulse takes to expand. It happens once. */
const PULSE = 3 * HOUR;
const radius = (count: number) => 3.5 + 1.3 * Math.sqrt(count);

interface Point extends Country, CountryState {}

export default function SpreadMap(props: {
  countries: Country[];
  states: Map<string, CountryState>;
  now: number;
  selected: string | null;
  showPulse: boolean;
  color: Rgb;
  onSelect: (code: string | null) => void;
}) {
  const { countries, states, now, selected, showPulse, color, onSelect } = props;
  const box = useRef<HTMLDivElement>(null);
  const overlay = useRef<MapLibreOverlay | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!box.current) return;
    let map: MapLibre | undefined;
    try {
      setWorkerUrl(new URL("/maplibre/maplibre-gl-worker.mjs", location.href).href);
      map = new MapLibre({
        container: box.current,
        style: {
          version: 8,
          sources: { land: { type: "geojson", data: "/map/land.json", attribution: "Land: Natural Earth" } },
          layers: [
            { id: "sea", type: "background", paint: { "background-color": "#0b1a2b" } },
            { id: "land", type: "fill", source: "land", paint: { "fill-color": "#1d3a56" } },
          ],
        },
        bounds: [[-130, -45], [160, 68]],
        fitBoundsOptions: { padding: 8 },
        renderWorldCopies: false,
        dragRotate: false,
        pitchWithRotate: false,
        cooperativeGestures: true,
        attributionControl: { compact: false },
      });
      map.touchZoomRotate.disableRotation();
      map.addControl(new NavigationControl({ showCompass: false }), "top-right");
      const o = new MapLibreOverlay({ interleaved: false, layers: [] });
      map.addControl(o);
      overlay.current = o;
    } catch (e) {
      // The rest of the page still works without a map, so degrade instead of crashing.
      console.error("Map failed to start", e);
      queueMicrotask(() => setFailed(true));
    }
    return () => {
      overlay.current = null;
      map?.remove();
    };
  }, []);

  useEffect(() => {
    const points: Point[] = [];
    for (const c of countries) {
      const s = states.get(c.code);
      if (s) points.push({ ...c, ...s });
    }
    points.sort((a, b) => b.count - a.count); // small circles stay on top and clickable
    const pulsing = showPulse ? points.filter((p) => now - p.first < PULSE) : [];
    const progress = (p: Point) => (now - p.first) / PULSE;
    overlay.current?.setProps({
      getCursor: ({ isHovering }: { isHovering: boolean }) => (isHovering ? "pointer" : "grab"),
      getTooltip: ({ object }: { object?: Point }) =>
        object ? { text: `${object.name}: ${object.count} ${object.count === 1 ? "article" : "articles"}` } : null,
      layers: [
        new ScatterplotLayer<Point>({
          id: "pulse", data: pulsing, radiusUnits: "pixels", lineWidthUnits: "pixels", filled: false, stroked: true,
          getPosition: (p) => [p.lon, p.lat], getLineWidth: 1.5,
          getRadius: (p) => radius(p.count) + 22 * progress(p),
          getLineColor: (p) => [...color, Math.round(220 * (1 - progress(p)))],
        }),
        new ScatterplotLayer<Point>({
          id: "countries", data: points, radiusUnits: "pixels", lineWidthUnits: "pixels", stroked: true, pickable: true,
          getPosition: (p) => [p.lon, p.lat], getRadius: (p) => radius(p.count),
          getFillColor: (p) => [...color, p.code === selected ? 235 : 125], getLineColor: [...color, 255],
          getLineWidth: (p) => (p.code === selected ? 3 : 1),
          onClick: ({ object }) => {
            if (object) onSelect(object.code === selected ? null : object.code);
          },
        }),
      ],
    });
  }, [countries, states, now, selected, showPulse, color, onSelect]);

  if (failed)
    return (
      <p role="alert" className="grid h-full place-items-center p-6 text-center">
        This browser cannot draw the map. The country and source lists below show the same information.
      </p>
    );
  return <div ref={box} className="h-full w-full" role="region" aria-label="World map of publisher countries" />;
}
