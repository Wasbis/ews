"use client";

import { useState } from "react";
import { Map, Source, Layer, Marker, Popup, NavigationControl } from "react-map-gl/maplibre";
import "maplibre-gl/dist/maplibre-gl.css";
import type { Site } from "@/lib/types";
import { LEVEL_COLORS } from "@/lib/api";

const OSM_STYLE = {
  version: 8 as const,
  sources: {
    osm: {
      type: "raster" as const,
      tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
      tileSize: 256,
      attribution: "&copy; OpenStreetMap contributors",
    },
  },
  layers: [{ id: "osm", type: "raster" as const, source: "osm" }],
};

interface Props {
  site: Site;
  heatmap: GeoJSON.FeatureCollection;
  anomalyZone?: GeoJSON.Geometry | null;
}

// Color scale for per-pixel XCH4 deviation vs baseline
function pixelColor(pct: number): string {
  if (pct >= 8) return "#dc2626"; // red - tebal / anomali kuat
  if (pct >= 4) return "#f97316"; // orange
  if (pct >= 1) return "#eab308"; // yellow
  return "#22c55e"; // green - normal
}

interface PixelFeature {
  lon: number;
  lat: number;
  xch4_value: number;
  pct_vs_baseline: number;
  qa_value: number;
}

export default function SiteMap({ site, heatmap, anomalyZone }: Props) {
  const [showHeatmap, setShowHeatmap] = useState(true);
  const [showPoints, setShowPoints] = useState(true);
  const [selectedPixel, setSelectedPixel] = useState<PixelFeature | null>(null);

  const aoiCollection: GeoJSON.FeatureCollection = {
    type: "FeatureCollection",
    features: site.aoi_geojson
      ? [
          {
            type: "Feature",
            geometry: site.aoi_geojson,
            properties: { status: site.status },
          },
        ]
      : [],
  };

  const pixelPoints: PixelFeature[] = heatmap.features
    .filter((f) => f.geometry.type === "Point")
    .map((f) => {
      const [lon, lat] = (f.geometry as GeoJSON.Point).coordinates;
      const props = (f.properties || {}) as Record<string, number>;
      return {
        lon,
        lat,
        xch4_value: props.xch4_value,
        pct_vs_baseline: props.pct_vs_baseline,
        qa_value: props.qa_value,
      };
    });

  const anomalyCollection: GeoJSON.FeatureCollection | null = anomalyZone
    ? { type: "FeatureCollection", features: [{ type: "Feature", geometry: anomalyZone, properties: {} }] }
    : null;

  return (
    <div className="relative h-[400px] w-full overflow-hidden rounded-lg border border-gray-200">
      <Map
        initialViewState={{ longitude: site.lon, latitude: site.lat, zoom: 11 }}
        mapStyle={OSM_STYLE}
        style={{ width: "100%", height: "100%" }}
      >
        <NavigationControl position="top-left" />

        <Source id="aoi" type="geojson" data={aoiCollection}>
          <Layer
            id="aoi-fill"
            type="fill"
            paint={{ "fill-color": LEVEL_COLORS[site.status], "fill-opacity": 0.1 }}
          />
          <Layer
            id="aoi-outline"
            type="line"
            paint={{ "line-color": LEVEL_COLORS[site.status], "line-width": 2 }}
          />
        </Source>

        {showHeatmap && (
          <Source id="heatmap" type="geojson" data={heatmap}>
            <Layer
              id="heatmap-layer"
              type="heatmap"
              paint={{
                "heatmap-weight": ["interpolate", ["linear"], ["get", "pct_vs_baseline"], 0, 0, 100, 1],
                "heatmap-intensity": 0.8,
                "heatmap-radius": 25,
                "heatmap-opacity": 0.6,
                "heatmap-color": [
                  "interpolate",
                  ["linear"],
                  ["heatmap-density"],
                  0,
                  "rgba(0,0,0,0)",
                  0.3,
                  "#22c55e",
                  0.6,
                  "#eab308",
                  1,
                  "#dc2626",
                ],
              }}
            />
          </Source>
        )}

        {/* Anomaly sector overlay - area melebihi k-threshold (FR-01) */}
        {anomalyCollection && (
          <Source id="anomaly-zone" type="geojson" data={anomalyCollection}>
            <Layer
              id="anomaly-zone-fill"
              type="fill"
              filter={["==", ["geometry-type"], "Polygon"]}
              paint={{ "fill-color": "#dc2626", "fill-opacity": 0.2 }}
            />
            <Layer
              id="anomaly-zone-outline"
              type="line"
              filter={["==", ["geometry-type"], "Polygon"]}
              paint={{ "line-color": "#dc2626", "line-width": 2, "line-dasharray": [2, 1] }}
            />
          </Source>
        )}

        {/* Per-pixel CH4 markers - klik untuk lihat nilai XCH4 & deviasi vs baseline */}
        {showPoints &&
          pixelPoints.map((p, idx) => (
            <Marker
              key={idx}
              longitude={p.lon}
              latitude={p.lat}
              anchor="center"
              onClick={(e) => {
                e.originalEvent.stopPropagation();
                setSelectedPixel(p);
              }}
            >
              <div
                className="h-3.5 w-3.5 cursor-pointer rounded-full border border-white shadow"
                style={{ backgroundColor: pixelColor(p.pct_vs_baseline) }}
                title={`XCH4: ${p.xch4_value.toFixed(1)} ppb (${p.pct_vs_baseline > 0 ? "+" : ""}${p.pct_vs_baseline.toFixed(1)}% vs baseline)`}
              />
            </Marker>
          ))}

        {selectedPixel && (
          <Popup
            longitude={selectedPixel.lon}
            latitude={selectedPixel.lat}
            anchor="bottom"
            onClose={() => setSelectedPixel(null)}
            closeOnClick={false}
          >
            <div className="space-y-1 text-xs">
              <p className="font-semibold">Pixel CH4</p>
              <p>XCH4: {selectedPixel.xch4_value.toFixed(1)} ppb</p>
              <p>
                vs baseline:{" "}
                <span style={{ color: pixelColor(selectedPixel.pct_vs_baseline) }}>
                  {selectedPixel.pct_vs_baseline > 0 ? "+" : ""}
                  {selectedPixel.pct_vs_baseline.toFixed(1)}%
                </span>
              </p>
              <p className="text-gray-500">QA: {selectedPixel.qa_value.toFixed(2)}</p>
              <p className="text-gray-400">
                {selectedPixel.lat.toFixed(4)}, {selectedPixel.lon.toFixed(4)}
              </p>
            </div>
          </Popup>
        )}
      </Map>

      <div className="absolute right-3 top-3 z-10 space-y-1 rounded-lg bg-white/95 p-3 text-sm shadow">
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={showHeatmap} onChange={(e) => setShowHeatmap(e.target.checked)} />
          Heatmap XCH4
        </label>
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={showPoints} onChange={(e) => setShowPoints(e.target.checked)} />
          Titik pixel CH4
        </label>
        {anomalyCollection && (
          <p className="flex items-center gap-2 text-red-600">
            <span className="inline-block h-2.5 w-2.5 rounded-sm border border-red-600 bg-red-600/20" />
            Sektor anomali
          </p>
        )}
      </div>
    </div>
  );
}
