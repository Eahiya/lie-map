"use client";

import { IconLayer, PathLayer, ScatterplotLayer } from "@deck.gl/layers";
import { MapLibreOverlay } from "@deck.gl/maplibre";
import { type LngLatBoundsLike, Map as MapLibre, NavigationControl, setWorkerUrl } from "maplibre-gl";
import { useEffect, useMemo, useRef, useState } from "react";
import type { Country, Link } from "@/lib/investigation";
import { type Arc, arcsBetween, type Dot, dotRadius, layoutDots } from "@/lib/layout";
import { type Rgb, type Stance, STANCES } from "@/lib/stance";
import { countAt, HOUR, type Timeline } from "@/lib/timeline";
import type { Moment } from "@/lib/wording";

/** Timeline time each effect lasts. Every one of them plays once. */
const PULSE = 1.2 * HOUR;
const FIRST = 3 * HOUR;
const RING = 5 * HOUR;
const DRAW = 1.5 * HOUR;
const BOUNDS: LngLatBoundsLike = [[-124, -42], [152, 66]];
const PAPER: Rgb = [243, 238, 227];
const ease = (k: number) => 1 - (1 - k) ** 3;

const CELL = 64;
const SHAPES: Stance[] = ["repeats", "reports-neutrally", "questions-or-debunks", "unclear"];
const ICONS = Object.fromEntries(
  SHAPES.map((s, i) => [s, { x: i * CELL, y: 0, width: CELL, height: CELL, anchorX: CELL / 2, anchorY: CELL / 2, mask: true }]),
);

/** The same shapes the legend uses: triangle, disc, diamond, open circle. All cover a similar area. */
function drawShapes(): string {
  const canvas = document.createElement("canvas");
  canvas.width = CELL * SHAPES.length;
  canvas.height = CELL;
  const g = canvas.getContext("2d")!;
  g.fillStyle = g.strokeStyle = "#fff";
  const poly = (points: [number, number][]) => {
    g.beginPath();
    points.forEach(([x, y]) => g.lineTo(x, y));
    g.closePath();
    g.fill();
  };
  poly([[32, 4], [61, 56], [3, 56]]);
  g.beginPath();
  g.arc(96, 32, 24, 0, 7);
  g.fill();
  poly([[160, 1], [191, 32], [160, 63], [129, 32]]);
  g.lineWidth = 11;
  g.beginPath();
  g.arc(224, 32, 20, 0, 7);
  g.stroke();
  return canvas.toDataURL();
}

const EVIDENCE = { hyperlink: "Links to", "named-credit": "Credits", "near-identical-text": "Possible link: nearly the same headline as" };

export interface Insets { top: number; right: number; bottom: number; left: number }

export default function SpreadMap(props: {
  t: Timeline;
  countries: Country[];
  links: Link[];
  now: number;
  moving: boolean;
  stance: Stance | null;
  selected: string | null;
  showConfirmed: boolean;
  showPossible: boolean;
  moment: Moment | null;
  insets: Insets;
  still: boolean;
  onSelect: (id: string | null) => void;
}) {
  const { t, countries, links, now, moving, stance, selected, showConfirmed, showPossible, moment, insets, still, onSelect } = props;
  const box = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MapLibre | null>(null);
  const overlay = useRef<MapLibreOverlay | null>(null);
  const touched = useRef(false);
  const settled = useRef(false);
  const [atlas, setAtlas] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  const [zoom, setZoom] = useState(1.4);

  useEffect(() => {
    if (!box.current) return;
    let map: MapLibre | undefined;
    try {
      setWorkerUrl(new URL("/maplibre/maplibre-gl-worker.mjs", location.href).href);
      map = new MapLibre({
        container: box.current,
        style: {
          version: 8,
          sources: { land: { type: "geojson", data: "/map/land.json" } },
          layers: [
            { id: "sea", type: "background", paint: { "background-color": "#0b1a2b" } },
            { id: "land", type: "fill", source: "land", paint: { "fill-color": "#1a344e" } },
          ],
        },
        center: [14, 25],
        zoom: 1.4,
        minZoom: -1,
        maxZoom: 7,
        renderWorldCopies: false,
        // By default the map refuses to leave empty space at its edges. The claim's text sits in that space.
        transformConstrain: (c, z) => {
          c.lng = Math.min(180, Math.max(-180, c.lng));
          c.lat = Math.min(80, Math.max(-75, c.lat));
          return { center: c, zoom: Math.min(7, Math.max(-1, z)) };
        },
        dragRotate: false,
        pitchWithRotate: false,
        cooperativeGestures: true,
        attributionControl: false,
      });
      map.touchZoomRotate.disableRotation();
      map.addControl(new NavigationControl({ showCompass: false }), "top-right");
      const o = new MapLibreOverlay({ interleaved: false, layers: [] });
      map.addControl(o);
      const m = map;
      m.on("zoom", () => setZoom(Math.round(m.getZoom() * 8) / 8));
      m.on("movestart", (e) => {
        if ("originalEvent" in e && e.originalEvent) touched.current = true;
      });
      mapRef.current = m;
      overlay.current = o;
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setAtlas(drawShapes());
    } catch (e) {
      // The rest of the page still works without a map, so degrade instead of crashing.
      console.error("Map failed to start", e);
      queueMicrotask(() => setFailed(true));
    }
    return () => {
      mapRef.current = null;
      overlay.current = null;
      map?.remove();
    };
  }, []);

  // Keep the world inside the free area until the reader moves the map.
  useEffect(() => {
    const fit = (glide: boolean) => {
      const m = mapRef.current;
      if (!m || touched.current) return;
      const view = m.cameraForBounds(BOUNDS, { padding: insets });
      if (!view) return;
      if (glide && settled.current) m.easeTo({ ...view, duration: 450 });
      else m.jumpTo(view);
      settled.current = true;
    };
    fit(!still);
    const onResize = () => fit(false);
    const m = mapRef.current;
    m?.on("resize", onResize);
    return () => void m?.off("resize", onResize);
  }, [insets, still]);

  const dots = useMemo(() => layoutDots(t, countries, zoom), [t, countries, zoom]);
  const arcs = useMemo(() => arcsBetween(links, dots), [links, dots]);
  const count = countAt({ ...t, times: dots.map((d) => d.time) }, now);
  const visible = useMemo(() => dots.slice(0, count), [dots, count]);
  const firsts = useMemo(() => {
    const m = new Map<string, Dot>();
    for (const d of dots) if (!m.has(d.article.country!)) m.set(d.article.country!, d);
    return new Set(m.values());
  }, [dots]);

  useEffect(() => {
    if (!atlas) return;
    const r = dotRadius(zoom);
    const on = (d: Dot) => !stance || d.article.stance === stance;
    const life = (d: Dot) => (firsts.has(d) ? FIRST : PULSE);
    const fresh = moving ? visible.filter((d) => now - d.time < life(d) && on(d)) : [];
    const home = moment && countries.find((c) => c.code === moment.check.country);
    const ringAge = moment && home && moving ? (now - moment.by) / RING : -1;
    const chosen = selected ? dots.filter((d) => d.article.id === selected && d.time <= now) : [];
    const name = (code: string | null) => countries.find((c) => c.code === code)?.name;

    const drawn = arcs.filter((a) => a.time <= now && (a.link.confidence === "confirmed" ? showConfirmed : showPossible) && on(a.to));
    const partial = (a: Arc) => {
      const k = moving ? ease(Math.min(1, (now - a.time) / DRAW)) : 1;
      return a.path.slice(0, Math.max(2, Math.ceil(k * a.path.length)));
    };
    const strokes = drawn.flatMap((a) => {
      const path = partial(a);
      if (a.link.confidence === "confirmed") return [{ arc: a, path }];
      const dashes = [];
      for (let i = 0; i + 1 < path.length; i += 2) dashes.push({ arc: a, path: path.slice(i, i + 2) });
      return dashes;
    });

    overlay.current?.setProps({
      pickingRadius: 6,
      getCursor: ({ isHovering }: { isHovering: boolean }) => (isHovering ? "pointer" : "grab"),
      getTooltip: ({ object }: { object?: Dot | { arc: Arc } }) => {
        if (!object) return null;
        const style = { background: "#10243a", color: "#f3eee3", border: "1px solid #35536f", fontSize: "13px", maxWidth: "280px" };
        if ("arc" in object) {
          const { from, to, link } = object.arc;
          return { text: `${to.article.publisher} (${name(to.article.country)})\n${EVIDENCE[link.evidence]}\n${from.article.publisher} (${name(from.article.country)})`, style };
        }
        return { text: `${object.article.publisher}, ${name(object.article.country)}\n${STANCES[object.article.stance].label}`, style };
      },
      layers: [
        new PathLayer<{ arc: Arc; path: [number, number][] }>({
          id: "arcs", data: strokes, widthUnits: "pixels", pickable: true, getPath: (d) => d.path,
          getWidth: (d) => (d.arc.link.confidence === "confirmed" ? 1.2 : 0.9),
          getColor: (d) => [...PAPER, moving && now - d.arc.time < 3 * DRAW ? 220 : 95],
          updateTriggers: { getColor: [now, moving] },
          onClick: ({ object }) => onSelect(object ? object.arc.to.article.id : null),
        }),
        new ScatterplotLayer<Dot>({
          id: "pulses", data: fresh, radiusUnits: "pixels", lineWidthUnits: "pixels", filled: false, stroked: true,
          getPosition: (d) => d.position,
          getRadius: (d) => r + (firsts.has(d) ? 30 : 9) * ease((now - d.time) / life(d)),
          getLineWidth: (d) => (firsts.has(d) ? 1.6 : 1),
          getLineColor: (d) => [...STANCES[d.article.stance].rgb, Math.round(230 * (1 - (now - d.time) / life(d)))],
        }),
        new IconLayer<Dot>({
          id: "articles", data: visible, iconAtlas: atlas, iconMapping: ICONS, pickable: true, sizeUnits: "pixels",
          getIcon: (d) => d.article.stance, getPosition: (d) => d.position, getSize: 2.3 * r,
          getColor: (d) => [...STANCES[d.article.stance].rgb, on(d) ? 255 : 38],
          updateTriggers: { getColor: stance, getSize: r },
          onClick: ({ object }) => onSelect(object ? object.article.id : null),
        }),
        new ScatterplotLayer<Dot>({
          id: "selected", data: chosen, radiusUnits: "pixels", lineWidthUnits: "pixels", filled: false, stroked: true,
          getPosition: (d) => d.position, getRadius: r + 5, getLineWidth: 2, getLineColor: [...PAPER, 255],
        }),
        new ScatterplotLayer({
          id: "fact-check", data: ringAge >= 0 && ringAge < 1 ? [home!] : [], radiusUnits: "pixels", lineWidthUnits: "pixels",
          filled: false, stroked: true, getPosition: (c: Country) => [c.lon, c.lat], getRadius: 8 + 420 * ease(ringAge),
          getLineWidth: 2.5, getLineColor: [...STANCES["questions-or-debunks"].rgb, Math.round(255 * (1 - Math.max(0, ringAge)) ** 1.5)],
        }),
      ],
    });
  }, [arcs, atlas, countries, dots, firsts, moment, moving, now, onSelect, selected, showConfirmed, showPossible, stance, visible, zoom]);

  if (failed)
    return (
      <p role="alert" className="grid h-full place-items-center p-6 text-center">
        This browser cannot draw the map. Open Sources to see the same articles as a list.
      </p>
    );
  return <div ref={box} className="h-full w-full text-ink" role="region" aria-label="World map of publisher countries" />;
}
