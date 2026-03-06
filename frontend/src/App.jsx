import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import EarthquakeFeed from "./components/EarthquakeFeed";
import EarthquakeMap from "./components/EarthquakeMap";

export default function App() {
  const [connected, setConnected] = useState(false);
  const [items, setItems] = useState([]);
  const [reconnecting, setReconnecting] = useState(false);
  const [loading, setLoading] = useState(true);
  
  const wsRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);
  const reconnectAttemptsRef = useRef(0);
  const keepAliveIntervalRef = useRef(null);
  const connectRef = useRef(null);
  const shouldReconnectRef = useRef(true);

  const wsUrl = useMemo(
    () => import.meta.env.VITE_WS_URL || "ws://localhost:8000/ws",
    []
  );

  const connect = useCallback(() => {
    if (!shouldReconnectRef.current) return;

    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }

    if (keepAliveIntervalRef.current) {
      clearInterval(keepAliveIntervalRef.current);
      keepAliveIntervalRef.current = null;
    }

    // Clear any existing connection
    if (wsRef.current) {
      wsRef.current.onclose = null;
      wsRef.current.close();
      wsRef.current = null;
    }

    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      console.log("WebSocket connected");
      setConnected(true);
      setReconnecting(false);
      reconnectAttemptsRef.current = 0;
      ws.send("hello"); // ensures backend receive_text() unblocks

      // Start keep-alive
      keepAliveIntervalRef.current = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send("ping");
        }
      }, 15000);
    };

    ws.onclose = () => {
      if (wsRef.current !== ws) return;

      console.log("WebSocket disconnected");
      setConnected(false);
      setLoading(true); // Reset loading state on disconnect
      
      // Clear keep-alive
      if (keepAliveIntervalRef.current) {
        clearInterval(keepAliveIntervalRef.current);
        keepAliveIntervalRef.current = null;
      }

      // Attempt reconnection with exponential backoff
      if (!shouldReconnectRef.current) {
        setReconnecting(false);
        return;
      }

      reconnectAttemptsRef.current += 1;
      const delay = Math.min(1000 * Math.pow(2, reconnectAttemptsRef.current), 30000);
      
      console.log(`Reconnecting in ${delay}ms (attempt ${reconnectAttemptsRef.current})...`);
      setReconnecting(true);
      
      reconnectTimeoutRef.current = setTimeout(() => {
        connectRef.current?.();
      }, delay);
    };

    ws.onerror = (error) => {
      console.error("WebSocket error:", error);
    };

    ws.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data);
        if (msg.type === "earthquakes:new") {
          setLoading(false); // Data received, no longer loading
          setItems((prev) => {
            const merged = [...msg.items, ...prev];

            // de-dupe by usgs_id
            const seen = new Set();
            const deduped = [];
            for (const q of merged) {
              if (!q?.usgs_id) continue;
              if (seen.has(q.usgs_id)) continue;
              seen.add(q.usgs_id);
              deduped.push(q);
            }

            // keep newest first
            deduped.sort((a, b) => (b.time_ms ?? 0) - (a.time_ms ?? 0));
            return deduped.slice(0, 200);
          });
        }
      } catch (e) {
        console.error("bad ws message", e);
      }
    };
  }, [wsUrl]);

  useEffect(() => {
    // Store connect function in ref so it can be called recursively
    connectRef.current = connect;
  }, [connect]);

  useEffect(() => {
    shouldReconnectRef.current = true;
    connect();

    return () => {
      shouldReconnectRef.current = false;

      // Cleanup on unmount
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
        reconnectTimeoutRef.current = null;
      }
      if (keepAliveIntervalRef.current) {
        clearInterval(keepAliveIntervalRef.current);
        keepAliveIntervalRef.current = null;
      }
      if (wsRef.current) {
        wsRef.current.onclose = null;
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [connect]);

  return (
    <div className="app-shell px-4 py-6 sm:px-6 lg:px-8">
      <div className="ambient-shape ambient-one" />
      <div className="ambient-shape ambient-two" />

      <div className="relative max-w-7xl mx-auto space-y-6">
        <header className="surface rounded-3xl p-6 sm:p-8">
          <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between gap-6">
            <div className="space-y-3">
              <p className="eyebrow">Realtime Seismic Intelligence</p>
              <h1 className="font-display text-4xl sm:text-5xl lg:text-6xl tracking-tight leading-tight">
                Earth Intel Dashboard 🌍
              </h1>
              <p className="text-sm sm:text-base text-slate-700/90 max-w-2xl">
                Live earthquake signals from USGS with magnitude grading and clear geospatial context.
              </p>
            </div>

            <div className="w-full lg:w-auto flex flex-col sm:flex-row gap-3">
              <div className="status-pill">
                <div className="relative">
                  <div className={`w-3 h-3 rounded-full ${connected ? "bg-emerald-500" : reconnecting ? "bg-amber-500" : "bg-rose-500"}`} />
                  {connected && <div className="absolute inset-0 w-3 h-3 rounded-full bg-emerald-500 pulse-ring" />}
                </div>
                <div className="flex flex-col">
                  <span className="status-label">Stream</span>
                  <span className="status-value">{connected ? "Live" : reconnecting ? "Reconnecting" : "Offline"}</span>
                </div>
              </div>

              <div className="metric-pill">
                <span className="status-label">Tracked</span>
                <span className="status-value">{items.length}</span>
              </div>
            </div>
          </div>
        </header>

        {loading && items.length === 0 ? (
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
            <div className="surface rounded-3xl p-6 animate-pulse xl:col-span-8">
              <div className="h-8 bg-slate-300/40 rounded-xl w-48 mb-4 shimmer"></div>
              <div className="h-[26rem] xl:h-[32rem] bg-slate-200/60 rounded-2xl shimmer"></div>
            </div>
            <div className="surface rounded-3xl p-6 animate-pulse xl:col-span-4">
              <div className="h-8 bg-slate-300/40 rounded-xl w-48 mb-4 shimmer"></div>
              <div className="space-y-3">
                {[1, 2, 3, 4, 5].map((i) => (
                  <div key={i} className="surface-soft rounded-xl p-4">
                    <div className="h-5 bg-slate-300/40 rounded w-3/4 mb-2 shimmer"></div>
                    <div className="h-4 bg-slate-200/70 rounded w-1/2 shimmer"></div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
            <div className="xl:col-span-8">
              <EarthquakeMap items={items} />
            </div>
            <div className="xl:col-span-4">
              <EarthquakeFeed items={items.slice(0, 50)} />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
