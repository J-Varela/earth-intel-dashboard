function fmtTime(ms) {
  try {
    const date = new Date(ms);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    
    if (diffMins < 1) return 'just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    return date.toLocaleDateString();
  } catch {
    return String(ms);
  }
}

function getMagnitudeClass(mag) {
  if (mag >= 7) return 'magnitude-major';
  if (mag >= 6) return 'magnitude-strong';
  if (mag >= 5) return 'magnitude-moderate';
  if (mag >= 4) return 'magnitude-light';
  return 'magnitude-minor';
}

function getMagnitudeLabel(mag) {
  if (mag >= 7) return 'Major';
  if (mag >= 6) return 'Strong';
  if (mag >= 5) return 'Moderate';
  if (mag >= 4) return 'Light';
  return 'Minor';
}

export default function EarthquakeFeed({ items }) {
  return (
    <div className="feed-panel surface rounded-3xl p-6 flex flex-col">
      <div className="flex items-center justify-between mb-6">
        <h2 className="font-display text-2xl sm:text-3xl tracking-tight flex items-center gap-2">
          <span>Event Feed</span>
        </h2>
        <div className="surface-soft px-3 py-1.5 rounded-lg">
          <span className="text-xs text-slate-700">{items.length} events</span>
        </div>
      </div>

      <div className="space-y-3 overflow-y-auto pr-2 custom-scrollbar max-h-[30rem] sm:max-h-[34rem] xl:max-h-[38rem]">
        {items.length === 0 ? (
          <div className="surface-soft rounded-2xl p-8 text-center">
            <div className="text-xl mb-3 font-display">No Events Yet</div>
            <div className="text-slate-700">Waiting for incoming seismic activity.</div>
            <div className="text-xs text-slate-500 mt-2">Listening to the USGS stream</div>
          </div>
        ) : (
          items.map((q, idx) => {
            const mag = q.magnitude ?? 0;
            return (
              <div 
                key={q.usgs_id} 
                className={`surface-soft rounded-2xl p-4 transform transition-all duration-300 hover:-translate-y-0.5 ${
                  idx === 0 ? 'ring-2 ring-sky-500/40' : ''
                }`}
              >
                <div className="flex items-start justify-between gap-3 mb-2">
                  <div className="flex items-center gap-2">
                    <span className={`px-2 py-1 rounded-lg text-xs font-bold border ${getMagnitudeClass(mag)}`}>
                      M{mag.toFixed(1)}
                    </span>
                    <span className={`px-2 py-0.5 rounded text-xs ${getMagnitudeClass(mag)}`}>
                      {getMagnitudeLabel(mag)}
                    </span>
                  </div>
                  <div className="text-xs text-slate-500 flex items-center gap-1">
                    <span>Updated</span>
                    {fmtTime(q.time_ms)}
                  </div>
                </div>
                <div className="font-medium text-slate-800 mb-2">
                  {q.place ?? "Unknown location"}
                </div>
                <div className="grid grid-cols-3 gap-2 text-xs text-slate-500">
                  <div className="bg-white/65 rounded px-2 py-1 border border-slate-200">
                    <div className="text-slate-500">Lat</div>
                    <div className="text-slate-700">{Number(q.latitude).toFixed(2)}°</div>
                  </div>
                  <div className="bg-white/65 rounded px-2 py-1 border border-slate-200">
                    <div className="text-slate-500">Lon</div>
                    <div className="text-slate-700">{Number(q.longitude).toFixed(2)}°</div>
                  </div>
                  <div className="bg-white/65 rounded px-2 py-1 border border-slate-200">
                    <div className="text-slate-500">Depth</div>
                    <div className="text-slate-700">{Number(q.depth_km).toFixed(1)} km</div>
                  </div>
                </div>
                {idx === 0 && (
                  <div className="mt-2 text-xs text-sky-700 flex items-center gap-1">
                    <span className="inline-block w-1.5 h-1.5 rounded-full bg-sky-700 animate-pulse"></span>
                    Latest event
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
