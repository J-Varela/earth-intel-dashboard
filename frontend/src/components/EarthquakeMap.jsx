import { useEffect, useMemo } from "react";
import { MapContainer, TileLayer, CircleMarker, Popup, useMap } from "react-leaflet";
import "leaflet.heat";
import L from "leaflet";

function fmtTime(ms) {
  try {
    return new Date(ms).toLocaleString();
  } catch {
    return String(ms);
  }
}

function radiusFromMag(mag) {
  if (mag == null || Number.isNaN(mag)) return 4;
  const r = 4 + mag * 3;
  return Math.max(4, Math.min(18, r));
}

/**
 * 4) Heatmap layer
 * - Uses leaflet.heat
 * - Updates whenever items change
 */
function HeatLayer({ items }) {
  const map = useMap();

  const points = useMemo(() => {
    // Heat points: [lat, lon, intensity]
    // intensity: magnitude-weighted, clamped
    return (items || [])
      .map((q) => {
        const lat = Number(q.latitude);
        const lon = Number(q.longitude);
        const mag = Number(q.magnitude);
        if (!Number.isFinite(lat) || !Number.isFinite(lon)) return null;

        // Intensity: mag 0-8 -> ~0.1-1.0-ish
        const intensity = Number.isFinite(mag) ? Math.max(0.1, Math.min(1.0, mag / 6)) : 0.2;
        return [lat, lon, intensity];
      })
      .filter(Boolean);
  }, [items]);

  useEffect(() => {
    if (!map) return;

    const layer = L.heatLayer(points, {
      radius: 22,
      blur: 18,
      maxZoom: 6,
    });

    layer.addTo(map);

    return () => {
      map.removeLayer(layer);
    };
  }, [map, points]);

  return null;
}

export default function EarthquakeMap({ items }) {
  const center = [0, 0];
  const zoom = 2;

  return (
    <div className="map-panel surface rounded-3xl p-6 flex flex-col">
      <div className="flex items-center justify-between mb-6">
        <h2 className="font-display text-2xl sm:text-3xl tracking-tight flex items-center gap-2">
          <span>Global Epicenter Map</span>
        </h2>
        <div className="surface-soft px-3 py-1.5 rounded-lg">
          <span className="text-xs text-slate-700">{items.length} epicenters</span>
        </div>
      </div>

      <div className="map-viewport w-full overflow-hidden rounded-2xl border border-slate-400/20 shadow-xl shadow-slate-900/10">
        <MapContainer center={center} zoom={zoom} scrollWheelZoom className="h-full w-full">
          <TileLayer
            attribution='&copy; OpenStreetMap contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          {/* Heatmap below markers */}
          <HeatLayer items={items} />

          {items.map((q) => {
            const lat = Number(q.latitude);
            const lon = Number(q.longitude);
            if (!Number.isFinite(lat) || !Number.isFinite(lon)) return null;

            return (
              <CircleMarker
                key={q.usgs_id}
                center={[lat, lon]}
                radius={radiusFromMag(q.magnitude)}
                pathOptions={{ weight: 1, fillOpacity: 0.5 }}
              >
                <Popup>
                  <div className="space-y-1">
                    <div className="font-semibold">
                      M {q.magnitude ?? "?"} — {q.place ?? "Unknown location"}
                    </div>
                    <div className="text-sm opacity-80">{fmtTime(q.time_ms)}</div>
                    <div className="text-sm opacity-80">
                      lat {lat.toFixed(2)}, lon {lon.toFixed(2)}, depth{" "}
                      {Number(q.depth_km).toFixed(1)} km
                    </div>
                    <div className="text-xs opacity-60">{q.usgs_id}</div>
                  </div>
                </Popup>
              </CircleMarker>
            );
          })}
        </MapContainer>
      </div>

      <div className="mt-4 surface-soft rounded-xl p-3 text-xs text-slate-600 flex items-start gap-2">
        <span className="text-lg">Tip</span>
        <div>
          <div className="font-semibold text-slate-800 mb-1">Interactive Mode</div>
          <div>Map auto-follows newest events. Drag, zoom, or click markers for details. Heatmap shows seismic intensity.</div>
        </div>
      </div>
    </div>
  );
}
