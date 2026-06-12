"use client";

import { useState } from "react";
import Link from "next/link";
import { Map, Source, Layer, Marker, Popup, NavigationControl } from "react-map-gl/maplibre";
import "maplibre-gl/dist/maplibre-gl.css";
import type { Site, WeatherSystem } from "@/lib/types";
import { LEVEL_COLORS, LEVEL_LABELS } from "@/lib/api";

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
  sites: Site[];
  weatherSystems: WeatherSystem[];
  heatmap: GeoJSON.FeatureCollection;
}

export default function OverviewMap({ sites, weatherSystems, heatmap }: Props) {
  const [selectedSite, setSelectedSite] = useState<Site | null>(null);
  const [showHeatmap, setShowHeatmap] = useState(true);
  const [showWeather, setShowWeather] = useState(true);
  const [showProjection, setShowProjection] = useState(true);

  const aoiCollection: GeoJSON.FeatureCollection = {
    type: "FeatureCollection",
    features: sites
      .filter((s) => s.aoi_geojson)
      .map((s) => ({
        type: "Feature",
        geometry: s.aoi_geojson as GeoJSON.Polygon,
        properties: { id: s.id, name: s.name, status: s.status },
      })),
  };

  const projectionCollection: GeoJSON.FeatureCollection = {
    type: "FeatureCollection",
    features: weatherSystems
      .filter((w) => w.projected_path_geojson)
      .map((w) => ({
        type: "Feature",
        geometry: w.projected_path_geojson as GeoJSON.LineString,
        properties: { id: w.id },
      })),
  };

  return (
    <div className="relative h-[600px] w-full overflow-hidden rounded-lg border border-gray-200">
      <Map
        initialViewState={{ longitude: 113, latitude: -3, zoom: 4.3 }}
        mapStyle={OSM_STYLE}
        style={{ width: "100%", height: "100%" }}
      >
        <NavigationControl position="top-left" />

        {/* AOI polygons */}
        <Source id="aoi" type="geojson" data={aoiCollection}>
          <Layer
            id="aoi-fill"
            type="fill"
            paint={{
              "fill-color": [
                "match",
                ["get", "status"],
                "CRITICAL",
                LEVEL_COLORS.CRITICAL,
                "WARNING",
                LEVEL_COLORS.WARNING,
                "NORMAL",
                LEVEL_COLORS.NORMAL,
                LEVEL_COLORS.NO_DATA,
              ],
              "fill-opacity": 0.15,
            }}
          />
          <Layer
            id="aoi-outline"
            type="line"
            paint={{
              "line-color": [
                "match",
                ["get", "status"],
                "CRITICAL",
                LEVEL_COLORS.CRITICAL,
                "WARNING",
                LEVEL_COLORS.WARNING,
                "NORMAL",
                LEVEL_COLORS.NORMAL,
                LEVEL_COLORS.NO_DATA,
              ],
              "line-width": 2,
            }}
          />
        </Source>

        {/* XCH4 heatmap overlay */}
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

        {/* Active weather systems + projected path */}
        {showWeather && (
          <>
            {showProjection && (
              <Source id="weather-projection" type="geojson" data={projectionCollection}>
                <Layer
                  id="weather-projection-line"
                  type="line"
                  paint={{ "line-color": "#2563eb", "line-width": 2, "line-dasharray": [2, 2] }}
                />
              </Source>
            )}
            {weatherSystems.map((w) => (
              <Marker key={`weather-${w.id}`} longitude={w.lon} latitude={w.lat} anchor="center">
                <div
                  title={`Sistem cuaca - TBB ${w.tbb_value}K`}
                  className="flex h-6 w-6 items-center justify-center rounded-full border-2 border-blue-600 bg-blue-200/70 text-xs"
                >
                  🌀
                </div>
              </Marker>
            ))}
          </>
        )}

        {/* Site markers */}
        {sites.map((site) => (
          <Marker
            key={site.id}
            longitude={site.lon}
            latitude={site.lat}
            anchor="center"
            onClick={(e) => {
              e.originalEvent.stopPropagation();
              setSelectedSite(site);
            }}
          >
            <div
              className="h-5 w-5 cursor-pointer rounded-full border-2 border-white shadow-md"
              style={{ backgroundColor: LEVEL_COLORS[site.status] }}
            />
          </Marker>
        ))}

        {selectedSite && (
          <Popup
            longitude={selectedSite.lon}
            latitude={selectedSite.lat}
            anchor="bottom"
            onClose={() => setSelectedSite(null)}
            closeOnClick={false}
          >
            <div className="space-y-1">
              <p className="font-semibold">{selectedSite.name}</p>
              <p>
                Status:{" "}
                <span style={{ color: LEVEL_COLORS[selectedSite.status] }}>{LEVEL_LABELS[selectedSite.status]}</span>
              </p>
              {selectedSite.last_alert_at && (
                <p className="text-gray-500">
                  Alert terakhir: {new Date(selectedSite.last_alert_at).toLocaleString("id-ID")}
                </p>
              )}
              <Link href={`/sites/${selectedSite.id}`} className="text-blue-600 underline">
                Lihat detail site →
              </Link>
            </div>
          </Popup>
        )}
      </Map>

      {/* Layer toggles */}
      <div className="absolute right-3 top-3 z-10 space-y-1 rounded-lg bg-white/95 p-3 text-sm shadow">
        <p className="mb-1 font-semibold text-gray-700">Layer</p>
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={showHeatmap} onChange={(e) => setShowHeatmap(e.target.checked)} />
          Heatmap XCH4
        </label>
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={showWeather} onChange={(e) => setShowWeather(e.target.checked)} />
          Sistem cuaca aktif
        </label>
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={showProjection} onChange={(e) => setShowProjection(e.target.checked)} />
          Proyeksi lintasan
        </label>
      </div>
    </div>
  );
}
