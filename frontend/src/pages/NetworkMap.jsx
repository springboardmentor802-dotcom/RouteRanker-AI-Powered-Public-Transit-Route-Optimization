import React, { useState, useEffect, useRef } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import {
  Map as MapIcon,
  Search,
  SlidersHorizontal,
  RotateCcw,
  Eye,
  EyeOff,
  ChevronRight,
  ChevronLeft,
  Sparkles,
  X,
  MapPin,
  Activity,
  Maximize2,
  Zap,
  Play,
  Pause,
  Navigation
} from 'lucide-react';
import api from '../api/client';

const STATUS_CONFIG = {
  Overcrowded: {
    color: '#F43F5E',       // Neon Rose-Crimson
    pulseColor: '#FDA4AF',  // Bright Coral Pulse
    glowClass: 'route-glow-overcrowded',
    flowClass: 'route-flow-fast',
    bg: 'bg-rose-500/10',
    border: 'border-rose-500/30',
    text: 'text-rose-400',
    badge: 'bg-rose-500/20 text-rose-300 border-rose-500/30',
    label: 'Overcrowded',
    desc: 'High frequency & heavy demand corridors'
  },
  Balanced: {
    color: '#22D3EE',       // Electric Cyan
    pulseColor: '#A5F3FC',  // Bright Ice Cyan Pulse
    glowClass: 'route-glow-balanced',
    flowClass: 'route-flow-medium',
    bg: 'bg-cyan-500/10',
    border: 'border-cyan-500/30',
    text: 'text-cyan-300',
    badge: 'bg-cyan-500/20 text-cyan-300 border-cyan-500/30',
    label: 'Balanced',
    desc: 'Optimal scheduled service matching demand'
  },
  Underutilized: {
    color: '#FBBF24',       // Warm Amber Gold
    pulseColor: '#FDE68A',  // Soft Gold Pulse
    glowClass: 'route-glow-underutilized',
    flowClass: '',
    bg: 'bg-amber-500/10',
    border: 'border-amber-500/30',
    text: 'text-amber-400',
    badge: 'bg-amber-500/20 text-amber-300 border-amber-500/30',
    label: 'Underutilized',
    desc: 'Low trip frequency, review for consolidation'
  }
};

export default function NetworkMap() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialQuery = searchParams.get('search') || '';

  const [loading, setLoading] = useState(true);
  const [routes, setRoutes] = useState([]);
  const [totalMatched, setTotalMatched] = useState(0);
  const [counts, setCounts] = useState({ Overcrowded: 0, Balanced: 0, Underutilized: 0 });
  const [totalNetwork, setTotalNetwork] = useState(0);

  // Filters & Search
  const [activeCategory, setActiveCategory] = useState('all');
  const [searchTerm, setSearchTerm] = useState(initialQuery);
  const [debouncedSearch, setDebouncedSearch] = useState(initialQuery);
  const [clusterFilter, setClusterFilter] = useState('all');
  const [recFilter, setRecFilter] = useState('all');
  const [minTrips, setMinTrips] = useState(0);
  const [sortBy, setSortBy] = useState('trips_desc');
  const [renderLimit, setRenderLimit] = useState(350);
  const [showFilters, setShowFilters] = useState(false);

  // Map UI & Visual Effects
  const [selectedRoute, setSelectedRoute] = useState(null);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [inspectorTab, setInspectorTab] = useState('summary'); // 'summary' | 'stops'
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [mapStyle, setMapStyle] = useState('dark'); // 'dark' | 'streets' | 'satellite'
  const [showStops, setShowStops] = useState(true);
  const [scaleByTrips, setScaleByTrips] = useState(true);
  const [animateFlow, setAnimateFlow] = useState(true);
  const [neonGlow, setNeonGlow] = useState(true);

  // Live Bus Simulation State
  const [busSimPlaying, setBusSimPlaying] = useState(true);
  const [currentSimStop, setCurrentSimStop] = useState('');

  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const layersGroupRef = useRef(null);
  const stopsGroupRef = useRef(null);
  const simGroupRef = useRef(null);
  const baseTileLayerRef = useRef(null);
  const stopMarkersRef = useRef({});
  const busMarkerRef = useRef(null);

  // Sync URL ?search= parameter
  useEffect(() => {
    const q = searchParams.get('search');
    if (q !== null && q !== searchTerm) {
      setSearchTerm(q);
      setDebouncedSearch(q);
    }
  }, [searchParams]);

  // Debounce search input
  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(searchTerm);
    }, 250);
    return () => clearTimeout(timer);
  }, [searchTerm]);

  // 1. Fetch filtered map routes from backend
  useEffect(() => {
    const fetchMapData = async () => {
      try {
        setLoading(true);
        const res = await api.get('/map/routes', {
          params: {
            category: activeCategory,
            search: debouncedSearch,
            cluster: clusterFilter,
            recommendation: recFilter,
            min_trips: minTrips,
            sort_by: sortBy,
            limit: renderLimit
          }
        });
        setRoutes(res.data.routes || []);
        setTotalMatched(res.data.total_matched || 0);
        setCounts(res.data.counts || { Overcrowded: 0, Balanced: 0, Underutilized: 0 });
        setTotalNetwork(res.data.total_network || 0);
      } catch (err) {
        console.error('Failed to load map data:', err);
      } finally {
        setLoading(false);
      }
    };
    fetchMapData();
  }, [activeCategory, debouncedSearch, clusterFilter, recFilter, minTrips, sortBy, renderLimit]);

  // 2. Initialize Leaflet Map (PreferSVG for crisp CSS flow animations & neon glow!)
  useEffect(() => {
    if (!mapContainerRef.current) return;

    const checkAndInitLeaflet = () => {
      if (typeof window.L === 'undefined') {
        setTimeout(checkAndInitLeaflet, 100);
        return;
      }

      if (mapInstanceRef.current) return;

      const L = window.L;
      const initialCenter = [17.385044, 78.486671];

      const map = L.map(mapContainerRef.current, {
        center: initialCenter,
        zoom: 11,
        zoomControl: false,
        attributionControl: false,
        preferCanvas: false // SVG renderer enables smooth CSS glow & dash-flow animations!
      });

      L.control.zoom({ position: 'bottomright' }).addTo(map);

      const darkTiles = L.tileLayer(
        'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
        { maxZoom: 19, subdomains: 'abcd' }
      );
      darkTiles.addTo(map);
      baseTileLayerRef.current = darkTiles;

      layersGroupRef.current = L.featureGroup().addTo(map);
      stopsGroupRef.current = L.featureGroup().addTo(map);
      simGroupRef.current = L.featureGroup().addTo(map);

      mapInstanceRef.current = map;
      setTimeout(() => map.invalidateSize(), 300);
    };

    checkAndInitLeaflet();

    return () => {
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
      }
    };
  }, []);

  // 3. Switch Tile Style (Dark vs Streets vs Satellite)
  useEffect(() => {
    if (!mapInstanceRef.current || !window.L || !baseTileLayerRef.current) return;
    const L = window.L;
    const map = mapInstanceRef.current;

    map.removeLayer(baseTileLayerRef.current);
    if (mapStyle === 'dark') {
      baseTileLayerRef.current = L.tileLayer(
        'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
        { maxZoom: 19, subdomains: 'abcd' }
      );
    } else if (mapStyle === 'streets') {
      baseTileLayerRef.current = L.tileLayer(
        'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
        { maxZoom: 19 }
      );
    } else {
      baseTileLayerRef.current = L.tileLayer(
        'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        { maxZoom: 19 }
      );
    }
    baseTileLayerRef.current.addTo(map);
    baseTileLayerRef.current.bringToBack();
  }, [mapStyle]);

  // 4. Render Multi-Layered Neon Glow & Animated Flow Route Lines
  useEffect(() => {
    if (!mapInstanceRef.current || !layersGroupRef.current || !window.L) return;
    const L = window.L;
    const layersGroup = layersGroupRef.current;

    layersGroup.clearLayers();

    routes.forEach((route) => {
      if (!route.coordinates || route.coordinates.length < 2) return;

      const conf = STATUS_CONFIG[route.performance] || STATUS_CONFIG.Balanced;
      const isSelected = selectedRoute && selectedRoute.route_id === route.route_id;

      let baseWeight = 2.6;
      if (scaleByTrips) {
        const trips = route.total_trips || 0;
        if (trips >= 80) baseWeight = 4.8;
        else if (trips >= 40) baseWeight = 3.6;
        else if (trips >= 15) baseWeight = 2.6;
        else baseWeight = 1.8;
      }

      const dimFactor = selectedRoute && !isSelected ? 0.22 : 0.72;

      // Layer 1: Base Glowing Corridor Line
      const baseClass = [
        'transition-all duration-200 cursor-pointer',
        neonGlow ? (isSelected ? 'route-glow-selected' : conf.glowClass) : ''
      ].join(' ');

      const baseLine = L.polyline(route.coordinates, {
        color: isSelected ? '#38BDF8' : conf.color,
        weight: isSelected ? 7 : baseWeight,
        opacity: isSelected ? 0.95 : dimFactor,
        lineCap: 'round',
        lineJoin: 'round',
        dashArray: route.performance === 'Underutilized' && !isSelected ? '6, 8' : null,
        className: baseClass
      });

      baseLine.bindTooltip(
        `<div class="px-1.5 py-0.5 text-xs font-semibold">
          <div class="flex items-center gap-1.5 text-white">
            <span class="inline-block w-2 h-2 rounded-full" style="background:${conf.color}"></span>
            <span>${route.route_name || 'Route ' + route.route_id}</span>
          </div>
          <div class="text-[11px] font-mono mt-0.5" style="color: ${conf.pulseColor}">${route.performance} &bull; ${route.total_trips || 0} trips &bull; ${route.stop_count || 0} stops</div>
        </div>`,
        { sticky: true, className: 'leaflet-dark-tooltip' }
      );

      baseLine.on('click', () => {
        handleSelectRoute(route);
      });

      layersGroup.addLayer(baseLine);

      // Layer 2: Animated Energy Flow Thread (on Overcrowded, Balanced, or Selected routes)
      if (animateFlow && (isSelected || (!selectedRoute && route.performance !== 'Underutilized'))) {
        const flowLine = L.polyline(route.coordinates, {
          color: isSelected ? '#FFFFFF' : conf.pulseColor,
          weight: isSelected ? 2.5 : Math.max(1.2, baseWeight * 0.42),
          opacity: isSelected ? 0.95 : 0.55,
          dashArray: isSelected ? '10, 14' : route.performance === 'Overcrowded' ? '8, 16' : '6, 18',
          lineCap: 'round',
          interactive: false,
          className: isSelected ? 'route-flow-selected' : conf.flowClass
        });
        layersGroup.addLayer(flowLine);
        if (isSelected) flowLine.bringToFront();
      }

      if (isSelected) {
        baseLine.bringToFront();
      }
    });
  }, [routes, selectedRoute, scaleByTrips, animateFlow, neonGlow]);

  // 5. Render Pulsing Terminus Beacons & Stop Nodes for Selected Route
  useEffect(() => {
    if (!mapInstanceRef.current || !stopsGroupRef.current || !window.L) return;
    const L = window.L;
    stopsGroupRef.current.clearLayers();
    stopMarkersRef.current = {};

    if (!selectedRoute || !showStops || !selectedRoute.stops || selectedRoute.stops.length === 0) {
      return;
    }

    const conf = STATUS_CONFIG[selectedRoute.performance] || STATUS_CONFIG.Balanced;
    selectedRoute.stops.forEach((stop, idx) => {
      const isStart = idx === 0;
      const isEnd = idx === selectedRoute.stops.length - 1;
      const isTerminus = isStart || isEnd;

      if (isTerminus) {
        const ringColor = isStart ? '#10B981' : '#F43F5E';
        const beaconIcon = L.divIcon({
          className: 'custom-div-icon',
          html: `<div class="transit-beacon-wrap" style="color: ${ringColor}">
                  <div class="transit-beacon-ring" style="background: ${ringColor}55;"></div>
                  <div class="transit-beacon-core" style="background: ${ringColor};"></div>
                </div>`,
          iconSize: [24, 24],
          iconAnchor: [12, 12]
        });

        const marker = L.marker([stop.lat, stop.lon], { icon: beaconIcon });
        marker.bindTooltip(
          `<div class="text-xs">
            <span class="font-bold text-white">#${stop.seq} ${stop.name}</span>
            <div class="text-[10px] font-bold" style="color:${ringColor}">${isStart ? 'Origin Terminus' : 'Destination Terminus'}</div>
          </div>`,
          { className: 'leaflet-dark-tooltip' }
        );
        stopsGroupRef.current.addLayer(marker);
        stopMarkersRef.current[stop.stop_id] = marker;
      } else {
        const marker = L.circleMarker([stop.lat, stop.lon], {
          radius: 4,
          fillColor: '#E2E8F0',
          color: conf.color,
          weight: 2,
          opacity: 1,
          fillOpacity: 0.95
        });

        marker.bindTooltip(
          `<div class="text-xs"><span class="font-bold text-indigo-300">#${stop.seq}</span>: ${stop.name}</div>`,
          { className: 'leaflet-dark-tooltip' }
        );
        stopsGroupRef.current.addLayer(marker);
        stopMarkersRef.current[stop.stop_id] = marker;
      }
    });
  }, [selectedRoute, showStops]);

  // 6. Live Animated Virtual Bus Simulation Along Selected Route
  useEffect(() => {
    if (!mapInstanceRef.current || !simGroupRef.current || !window.L) return;
    const L = window.L;
    simGroupRef.current.clearLayers();
    busMarkerRef.current = null;

    if (!selectedRoute || !selectedRoute.coordinates || selectedRoute.coordinates.length < 2) {
      setCurrentSimStop('');
      return;
    }

    const coords = selectedRoute.coordinates;
    const stops = selectedRoute.stops || [];

    const busIcon = L.divIcon({
      className: 'custom-bus-icon',
      html: `<div class="transit-beacon-wrap">
               <div class="transit-beacon-ring" style="background: rgba(56, 189, 248, 0.45); width: 34px; height: 34px;"></div>
               <div class="live-bus-marker">🚌</div>
             </div>`,
      iconSize: [28, 28],
      iconAnchor: [14, 14]
    });

    const busMarker = L.marker(coords[0], { icon: busIcon, zIndexOffset: 1000 });
    simGroupRef.current.addLayer(busMarker);
    busMarkerRef.current = busMarker;

    let segIdx = 0;
    let progress = 0;
    const stepSpeed = 0.045; // Smooth interpolation per frame tick

    const intervalId = setInterval(() => {
      if (!busSimPlaying || !busMarkerRef.current) return;

      progress += stepSpeed;
      if (progress >= 1) {
        progress = 0;
        segIdx = (segIdx + 1) % (coords.length - 1);
      }

      const p1 = coords[segIdx];
      const p2 = coords[segIdx + 1];
      const lat = p1[0] + (p2[0] - p1[0]) * progress;
      const lon = p1[1] + (p2[1] - p1[1]) * progress;

      busMarkerRef.current.setLatLng([lat, lon]);
      if (stops[segIdx]) {
        setCurrentSimStop(`Near #${stops[segIdx].seq} ${stops[segIdx].name}`);
      }
    }, 50);

    return () => clearInterval(intervalId);
  }, [selectedRoute, busSimPlaying]);

  // Select Route & Fetch Full Stop Sequence
  const handleSelectRoute = async (route) => {
    setSelectedRoute(route);
    setInspectorTab('summary');
    setBusSimPlaying(true);

    if (mapInstanceRef.current && window.L && route.coordinates?.length > 0) {
      const bounds = window.L.latLngBounds(route.coordinates);
      mapInstanceRef.current.fitBounds(bounds, { padding: [70, 70], maxZoom: 14 });
    }

    if (!route.stops) {
      try {
        setLoadingDetail(true);
        const res = await api.get(`/map/route/${encodeURIComponent(route.route_id)}`);
        setSelectedRoute(res.data);
      } catch (err) {
        console.error('Failed to fetch route stop details:', err);
      } finally {
        setLoadingDetail(false);
      }
    }
  };

  const handleFocusStop = (stop) => {
    if (!mapInstanceRef.current) return;
    mapInstanceRef.current.setView([stop.lat, stop.lon], 15, { animate: true });
    const marker = stopMarkersRef.current[stop.stop_id];
    if (marker) {
      marker.openTooltip();
    }
  };

  const handleResetView = () => {
    if (!mapInstanceRef.current) return;
    setSelectedRoute(null);
    if (stopsGroupRef.current) stopsGroupRef.current.clearLayers();
    if (simGroupRef.current) simGroupRef.current.clearLayers();
    mapInstanceRef.current.setView([17.385044, 78.486671], 11);
  };

  const handleClearFilters = () => {
    setActiveCategory('all');
    setSearchTerm('');
    setDebouncedSearch('');
    setClusterFilter('all');
    setRecFilter('all');
    setMinTrips(0);
    setSortBy('trips_desc');
    setSearchParams({});
  };

  const activeFilterCount =
    (activeCategory !== 'all' ? 1 : 0) +
    (clusterFilter !== 'all' ? 1 : 0) +
    (recFilter !== 'all' ? 1 : 0) +
    (minTrips > 0 ? 1 : 0) +
    (debouncedSearch ? 1 : 0);

  return (
    <div className="space-y-4">
      {/* Top Control & Filter Header */}
      <div className="relative overflow-hidden rounded-2xl border border-slate-800/90 bg-gradient-to-r from-slate-900/95 via-slate-900/90 to-indigo-950/50 p-4 shadow-xl backdrop-blur-md">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          {/* Left Title & Live Telemetry Badge */}
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-500/20 to-indigo-600/20 text-cyan-300 border border-cyan-500/30 shadow-lg shadow-cyan-500/10">
              <MapIcon className="h-5 w-5" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="text-base font-bold text-white">Live Cyber-Transit GIS Map</h3>
                <span className="inline-flex items-center gap-1.5 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-cyan-300">
                  <span className="h-1.5 w-1.5 rounded-full bg-cyan-400 animate-ping" />
                  {routes.length} / {totalMatched} Corridors Live
                </span>
              </div>
              <p className="text-xs text-slate-400">
                Animated energy corridors show scheduled flow intensity. Click any line to launch a live bus simulation.
              </p>
            </div>
          </div>

          {/* Right Category Filter Pills */}
          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => setActiveCategory('all')}
              className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                activeCategory === 'all'
                  ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-600/30'
                  : 'border border-slate-800 bg-slate-950/60 text-slate-300 hover:bg-slate-800 hover:text-white'
              }`}
            >
              <span>All</span>
              <span className="rounded-md bg-black/30 px-1.5 py-0.5 text-[10px] font-mono">
                {totalNetwork}
              </span>
            </button>

            <button
              onClick={() => setActiveCategory('overcrowded')}
              className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                activeCategory === 'overcrowded'
                  ? 'bg-rose-600 text-white shadow-lg shadow-rose-600/30'
                  : 'border border-rose-500/30 bg-rose-500/10 text-rose-300 hover:bg-rose-500/20'
              }`}
            >
              <span className="h-2 w-2 rounded-full bg-rose-400 animate-pulse shadow-[0_0_8px_#f43f5e]" />
              <span>Overcrowded</span>
              <span className="rounded-md bg-black/30 px-1.5 py-0.5 text-[10px] font-mono">
                {counts.Overcrowded}
              </span>
            </button>

            <button
              onClick={() => setActiveCategory('balanced')}
              className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                activeCategory === 'balanced'
                  ? 'bg-cyan-600 text-white shadow-lg shadow-cyan-600/30'
                  : 'border border-cyan-500/30 bg-cyan-500/10 text-cyan-300 hover:bg-cyan-500/20'
              }`}
            >
              <span className="h-2 w-2 rounded-full bg-cyan-400 shadow-[0_0_8px_#22d3ee]" />
              <span>Balanced</span>
              <span className="rounded-md bg-black/30 px-1.5 py-0.5 text-[10px] font-mono">
                {counts.Balanced}
              </span>
            </button>

            <button
              onClick={() => setActiveCategory('underutilized')}
              className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                activeCategory === 'underutilized'
                  ? 'bg-amber-600 text-white shadow-lg shadow-amber-600/30'
                  : 'border border-amber-500/30 bg-amber-500/10 text-amber-300 hover:bg-amber-500/20'
              }`}
            >
              <span className="h-2 w-2 rounded-full bg-amber-400 shadow-[0_0_8px_#fbbf24]" />
              <span>Underutilized</span>
              <span className="rounded-md bg-black/30 px-1.5 py-0.5 text-[10px] font-mono">
                {counts.Underutilized}
              </span>
            </button>

            <button
              onClick={() => setShowFilters(!showFilters)}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition ${
                showFilters || activeFilterCount > 0
                  ? 'border-indigo-500/50 bg-indigo-500/15 text-indigo-300'
                  : 'border-slate-700 bg-slate-800/80 text-slate-300 hover:text-white'
              }`}
            >
              <SlidersHorizontal className="h-3.5 w-3.5" />
              <span>Filters</span>
              {activeFilterCount > 0 && (
                <span className="rounded-full bg-indigo-500 px-1.5 py-0.2 text-[10px] font-bold text-white">
                  {activeFilterCount}
                </span>
              )}
            </button>
          </div>
        </div>

        {/* Expandable Advanced Filter Bar */}
        {showFilters && (
          <div className="mt-4 grid grid-cols-1 gap-3 border-t border-slate-800 pt-4 sm:grid-cols-2 lg:grid-cols-5">
            <div>
              <label className="block text-[10px] font-semibold uppercase tracking-wider text-slate-400 mb-1">
                AI Recommendation
              </label>
              <select
                value={recFilter}
                onChange={(e) => setRecFilter(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white focus:border-indigo-500 focus:outline-none"
              >
                <option value="all">All Routes</option>
                <option value="any">Has Any AI Suggestion</option>
                <option value="merge">Merge Candidates</option>
                <option value="split">Split Candidates</option>
                <option value="increase">Increase Frequency</option>
                <option value="reduce">Reduce / Review Frequency</option>
              </select>
            </div>

            <div>
              <label className="block text-[10px] font-semibold uppercase tracking-wider text-slate-400 mb-1">
                K-Means Route Group
              </label>
              <select
                value={clusterFilter}
                onChange={(e) => setClusterFilter(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white focus:border-indigo-500 focus:outline-none"
              >
                <option value="all">All Route Groups</option>
                <option value="0">Group 0 (Standard)</option>
                <option value="1">Group 1 (High Frequency)</option>
                <option value="2">Group 2 (Low Frequency)</option>
              </select>
            </div>

            <div>
              <label className="block text-[10px] font-semibold uppercase tracking-wider text-slate-400 mb-1">
                Minimum Daily Trips
              </label>
              <select
                value={minTrips}
                onChange={(e) => setMinTrips(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white focus:border-indigo-500 focus:outline-none"
              >
                <option value={0}>Any Trip Count</option>
                <option value={10}>10+ Trips / Day</option>
                <option value={30}>30+ Trips / Day</option>
                <option value={60}>60+ Trips / Day (Trunk)</option>
                <option value={100}>100+ Trips / Day (Express)</option>
              </select>
            </div>

            <div>
              <label className="block text-[10px] font-semibold uppercase tracking-wider text-slate-400 mb-1">
                Sort Routes By
              </label>
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white focus:border-indigo-500 focus:outline-none"
              >
                <option value="trips_desc">Most Trips First</option>
                <option value="trips_asc">Fewest Trips First</option>
                <option value="stops_desc">Most Bus Stops</option>
                <option value="coverage_desc">Longest Distance (km)</option>
                <option value="name_asc">Route Name (A-Z)</option>
              </select>
            </div>

            <div className="flex items-end gap-2">
              <div className="flex-1">
                <label className="block text-[10px] font-semibold uppercase tracking-wider text-slate-400 mb-1">
                  Map Display Limit
                </label>
                <select
                  value={renderLimit}
                  onChange={(e) => setRenderLimit(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white focus:border-indigo-500 focus:outline-none"
                >
                  <option value={200}>Top 200 Routes</option>
                  <option value={350}>Top 350 Routes</option>
                  <option value={600}>Top 600 Routes</option>
                  <option value={1031}>All {totalNetwork} Routes</option>
                </select>
              </div>
              {activeFilterCount > 0 && (
                <button
                  onClick={handleClearFilters}
                  title="Clear all filters"
                  className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-1.5 text-xs font-semibold text-rose-300 hover:bg-rose-500/20"
                >
                  Reset
                </button>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Main Map + Side Route Explorer Container */}
      <div className="relative flex h-[740px] w-full overflow-hidden rounded-2xl border border-slate-800 bg-slate-950 shadow-2xl">
        {/* Leaflet Map Canvas */}
        <div className="relative h-full w-full">
          <div ref={mapContainerRef} className="h-full w-full z-0 bg-slate-950" />

          {/* Loading Indicator Overlay */}
          {loading && (
            <div className="pointer-events-none absolute top-16 left-4 z-20 rounded-lg border border-cyan-500/30 bg-slate-900/90 px-3 py-1.5 text-xs font-medium text-cyan-300 shadow-lg backdrop-blur-md">
              Syncing live transit corridors...
            </div>
          )}

          {/* Map Visual Effects & Basemap Controls (Top Left) */}
          <div className="absolute top-4 left-4 z-10 flex flex-wrap items-center gap-2">
            <button
              onClick={handleResetView}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-slate-900/90 px-3 py-1.5 text-xs font-semibold text-slate-200 shadow-lg backdrop-blur-md transition hover:bg-slate-800 hover:text-white"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              <span>Reset</span>
            </button>

            {/* Basemap Switcher */}
            <div className="inline-flex rounded-xl border border-slate-700/80 bg-slate-900/90 p-0.5 shadow-lg backdrop-blur-md">
              {[
                { id: 'dark', label: 'Dark' },
                { id: 'streets', label: 'Street' },
                { id: 'satellite', label: 'Satellite' }
              ].map((s) => (
                <button
                  key={s.id}
                  onClick={() => setMapStyle(s.id)}
                  className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                    mapStyle === s.id
                      ? 'bg-indigo-600 text-white shadow-sm'
                      : 'text-slate-300 hover:text-white'
                  }`}
                >
                  {s.label}
                </button>
              ))}
            </div>

            {/* Animated Flow Toggle */}
            <button
              onClick={() => setAnimateFlow(!animateFlow)}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold shadow-lg backdrop-blur-md transition ${
                animateFlow
                  ? 'border-cyan-500/50 bg-cyan-950/80 text-cyan-300 shadow-cyan-500/15'
                  : 'border-slate-700/80 bg-slate-900/90 text-slate-300 hover:text-white'
              }`}
            >
              <Zap className={`h-3.5 w-3.5 ${animateFlow ? 'text-cyan-400 animate-pulse' : ''}`} />
              <span>Flow Pulse</span>
            </button>

            {/* Neon Glow Toggle */}
            <button
              onClick={() => setNeonGlow(!neonGlow)}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold shadow-lg backdrop-blur-md transition ${
                neonGlow
                  ? 'border-violet-500/50 bg-violet-950/80 text-violet-300'
                  : 'border-slate-700/80 bg-slate-900/90 text-slate-300 hover:text-white'
              }`}
            >
              <Sparkles className="h-3.5 w-3.5" />
              <span>Neon Glow</span>
            </button>

            <button
              onClick={() => setShowStops(!showStops)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-slate-900/90 px-3 py-1.5 text-xs font-semibold text-slate-200 shadow-lg backdrop-blur-md transition hover:bg-slate-800 hover:text-white"
            >
              {showStops ? <Eye className="h-3.5 w-3.5 text-emerald-400" /> : <EyeOff className="h-3.5 w-3.5 text-slate-400" />}
              <span>{showStops ? 'Stops On' : 'Stops Off'}</span>
            </button>

            <button
              onClick={() => setScaleByTrips(!scaleByTrips)}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold shadow-lg backdrop-blur-md transition ${
                scaleByTrips
                  ? 'border-indigo-500/50 bg-indigo-950/80 text-indigo-300'
                  : 'border-slate-700/80 bg-slate-900/90 text-slate-300 hover:text-white'
              }`}
            >
              <Activity className="h-3.5 w-3.5" />
              <span>Trip Weight</span>
            </button>
          </div>

          {/* Floating Cyber-Transit Legend (Bottom Left) */}
          <div className="absolute bottom-6 left-4 z-10 rounded-xl border border-slate-800/90 bg-slate-900/90 p-3.5 shadow-2xl backdrop-blur-md">
            <h5 className="text-[10px] font-bold uppercase tracking-widest text-slate-400">
              Corridor Pulse Legend
            </h5>
            <div className="mt-2.5 space-y-2 text-xs">
              <div className="flex items-center gap-2.5 text-slate-200">
                <span className="h-1 w-5 rounded-full bg-rose-500 shadow-[0_0_8px_#f43f5e]" />
                <span className="font-semibold text-rose-400">Overcrowded</span>
                <span className="text-[11px] text-slate-400 font-mono">({counts.Overcrowded})</span>
              </div>
              <div className="flex items-center gap-2.5 text-slate-200">
                <span className="h-1 w-5 rounded-full bg-cyan-400 shadow-[0_0_8px_#22d3ee]" />
                <span className="font-semibold text-cyan-300">Balanced</span>
                <span className="text-[11px] text-slate-400 font-mono">({counts.Balanced})</span>
              </div>
              <div className="flex items-center gap-2.5 text-slate-200">
                <span className="h-0.5 w-5 border-t-2 border-dashed border-amber-400" />
                <span className="font-semibold text-amber-400">Underutilized</span>
                <span className="text-[11px] text-slate-400 font-mono">({counts.Underutilized})</span>
              </div>
              <div className="mt-2 border-t border-slate-800 pt-2 flex items-center gap-3 text-[10px] text-slate-400">
                <span className="flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-emerald-400 shadow-[0_0_6px_#10b981]" /> Origin
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-rose-400 shadow-[0_0_6px_#f43f5e]" /> End
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="text-[11px]">🚌</span> Live Sim
                </span>
              </div>
            </div>
          </div>

          {/* Selected Route Inspector Card with Live Bus Simulator */}
          {selectedRoute && (
            <div
              className={`absolute bottom-6 z-20 w-11/12 max-w-lg rounded-2xl border border-cyan-500/30 bg-slate-900/95 p-5 shadow-2xl shadow-cyan-950/50 backdrop-blur-xl transition-all ${
                sidebarOpen ? 'left-4 lg:left-[calc(50%-10rem)] lg:-translate-x-1/2' : 'left-1/2 -translate-x-1/2'
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs rounded-md bg-cyan-500/20 border border-cyan-500/40 px-2 py-0.5 font-bold text-cyan-300">
                      Route {selectedRoute.route_id}
                    </span>
                    <span
                      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
                        STATUS_CONFIG[selectedRoute.performance]?.badge || ''
                      }`}
                    >
                      {selectedRoute.performance}
                    </span>
                    <span className="rounded-md bg-slate-800 px-2 py-0.5 text-[10px] font-mono text-slate-300">
                      Group {selectedRoute.cluster ?? 0}
                    </span>
                  </div>
                  <h4 className="mt-1.5 truncate text-base font-bold text-white">
                    {selectedRoute.route_name}
                  </h4>
                </div>

                <div className="flex items-center gap-1 shrink-0">
                  <button
                    onClick={() => setBusSimPlaying(!busSimPlaying)}
                    title={busSimPlaying ? 'Pause Live Bus Simulation' : 'Play Live Bus Simulation'}
                    className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-[11px] font-semibold transition ${
                      busSimPlaying
                        ? 'border-cyan-500/40 bg-cyan-500/15 text-cyan-300'
                        : 'border-slate-700 bg-slate-800 text-slate-300'
                    }`}
                  >
                    {busSimPlaying ? <Pause className="h-3 w-3" /> : <Play className="h-3 w-3" />}
                    <span>{busSimPlaying ? 'Sim Live' : 'Paused'}</span>
                  </button>

                  <button
                    onClick={() => {
                      if (mapInstanceRef.current && window.L && selectedRoute.coordinates?.length > 0) {
                        mapInstanceRef.current.fitBounds(window.L.latLngBounds(selectedRoute.coordinates), {
                          padding: [70, 70],
                          maxZoom: 14
                        });
                      }
                    }}
                    title="Zoom to fit route"
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
                  >
                    <Maximize2 className="h-4 w-4" />
                  </button>
                  <button
                    onClick={() => setSelectedRoute(null)}
                    title="Close Inspector"
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
              </div>

              {/* Live Bus Telemetry Strip */}
              {currentSimStop && (
                <div className="mt-2.5 flex items-center gap-2 rounded-lg border border-cyan-500/20 bg-cyan-950/30 px-3 py-1.5 text-[11px] text-cyan-200">
                  <Navigation className="h-3 w-3 text-cyan-400 animate-pulse shrink-0" />
                  <span className="truncate">
                    <span className="font-semibold text-cyan-400">Bus Tracker:</span> {currentSimStop}
                  </span>
                </div>
              )}

              {/* Inspector Tabs */}
              <div className="mt-3 flex gap-2 border-b border-slate-800 pb-2 text-xs">
                <button
                  onClick={() => setInspectorTab('summary')}
                  className={`rounded-lg px-3 py-1 font-semibold transition ${
                    inspectorTab === 'summary'
                      ? 'bg-indigo-600 text-white'
                      : 'text-slate-400 hover:bg-slate-800 hover:text-white'
                  }`}
                >
                  Route Summary
                </button>
                <button
                  onClick={() => setInspectorTab('stops')}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1 font-semibold transition ${
                    inspectorTab === 'stops'
                      ? 'bg-indigo-600 text-white'
                      : 'text-slate-400 hover:bg-slate-800 hover:text-white'
                  }`}
                >
                  <MapPin className="h-3.5 w-3.5" />
                  <span>Stops ({selectedRoute.stop_count || selectedRoute.stops?.length || 0})</span>
                </button>
              </div>

              {inspectorTab === 'summary' ? (
                <>
                  <div className="mt-3 grid grid-cols-3 gap-2">
                    <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-2.5 text-center">
                      <p className="text-[10px] text-slate-400">Daily Trips</p>
                      <p className="font-mono text-sm font-bold text-white">
                        {selectedRoute.total_trips || '-'}
                      </p>
                    </div>
                    <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-2.5 text-center">
                      <p className="text-[10px] text-slate-400">Bus Stops</p>
                      <p className="font-mono text-sm font-bold text-white">
                        {selectedRoute.stop_count || selectedRoute.stops?.length || '-'}
                      </p>
                    </div>
                    <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-2.5 text-center">
                      <p className="text-[10px] text-slate-400">Coverage</p>
                      <p className="font-mono text-sm font-bold text-white">
                        {selectedRoute.coverage_km ? `${selectedRoute.coverage_km} km` : '-'}
                      </p>
                    </div>
                  </div>

                  {selectedRoute.recommendation ? (
                    <div className="mt-3 rounded-xl border border-indigo-500/30 bg-indigo-950/40 p-3 text-xs">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-1.5 text-indigo-300 font-semibold">
                          <Sparkles className="h-3.5 w-3.5 text-indigo-400" />
                          <span>AI Suggestion: {selectedRoute.recommendation.type}</span>
                        </div>
                        <Link
                          to="/optimization"
                          className="text-[11px] font-semibold text-indigo-400 hover:text-indigo-300"
                        >
                          Details &rarr;
                        </Link>
                      </div>
                      <p className="mt-1 text-[11px] text-slate-300 line-clamp-2">
                        {selectedRoute.recommendation.justification}
                      </p>
                    </div>
                  ) : (
                    <div className="mt-3 rounded-xl border border-slate-800 bg-slate-950/40 p-2.5 text-center text-[11px] text-slate-400">
                      Route operates within balanced network parameters.
                    </div>
                  )}
                </>
              ) : (
                <div className="mt-3 max-h-44 overflow-y-auto pr-1 space-y-1">
                  {loadingDetail ? (
                    <p className="py-6 text-center text-xs text-slate-400">Loading stops...</p>
                  ) : selectedRoute.stops?.length > 0 ? (
                    selectedRoute.stops.map((stop, idx) => (
                      <button
                        key={`${stop.stop_id}-${stop.seq}`}
                        onClick={() => handleFocusStop(stop)}
                        className="flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-left text-xs transition hover:bg-slate-800/70"
                      >
                        <div className="flex items-center gap-2 min-w-0">
                          <span
                            className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full font-mono text-[10px] font-bold ${
                              idx === 0
                                ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                                : idx === selectedRoute.stops.length - 1
                                ? 'bg-rose-500/20 text-rose-300 border border-rose-500/40'
                                : 'bg-slate-800 text-slate-400'
                            }`}
                          >
                            {stop.seq}
                          </span>
                          <span className="truncate font-medium text-slate-200">{stop.name}</span>
                        </div>
                        <span className="shrink-0 text-[10px] text-cyan-400">Focus</span>
                      </button>
                    ))
                  ) : (
                    <p className="py-6 text-center text-xs text-slate-400">No stop details available.</p>
                  )}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Collapsible Route List Drawer (Right Side) */}
        <div
          className={`absolute top-0 right-0 bottom-0 z-20 flex flex-col border-l border-slate-800 bg-slate-900/95 backdrop-blur-xl transition-all duration-300 ${
            sidebarOpen ? 'w-80 sm:w-84' : 'w-0 border-l-0 overflow-hidden'
          }`}
        >
          {/* Search Header */}
          <div className="border-b border-slate-800 p-3.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                Route Explorer ({routes.length})
              </span>
              <button
                onClick={() => setSidebarOpen(false)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
                title="Hide route list"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>
            <div className="relative mt-2.5">
              <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
              <input
                type="text"
                placeholder="Search route ID, name, or stop..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full rounded-xl border border-slate-700/80 bg-slate-950/90 py-1.5 pl-8 pr-8 text-xs text-white placeholder-slate-500 focus:border-cyan-500 focus:outline-none"
              />
              {searchTerm && (
                <button
                  onClick={() => {
                    setSearchTerm('');
                    setDebouncedSearch('');
                    setSearchParams({});
                  }}
                  className="absolute right-2.5 top-2 text-slate-400 hover:text-white"
                  title="Clear search"
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              )}
            </div>
          </div>

          {/* Route List */}
          <div className="flex-1 overflow-y-auto divide-y divide-slate-800/50 p-1.5">
            {routes.length === 0 && !loading ? (
              <div className="p-6 text-center">
                <p className="text-xs font-semibold text-slate-300">No routes matched</p>
                <p className="mt-1 text-[11px] text-slate-500">
                  Try clearing your search or adjusting filters.
                </p>
                <button
                  onClick={handleClearFilters}
                  className="mt-3 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-500"
                >
                  Clear Filters
                </button>
              </div>
            ) : (
              routes.map((route) => {
                const conf = STATUS_CONFIG[route.performance] || STATUS_CONFIG.Balanced;
                const isSelected = selectedRoute && selectedRoute.route_id === route.route_id;

                return (
                  <div
                    key={route.route_id}
                    onClick={() => handleSelectRoute(route)}
                    className={`flex cursor-pointer items-center justify-between p-2.5 rounded-xl transition ${
                      isSelected
                        ? 'bg-cyan-500/15 border border-cyan-500/40 text-white shadow-sm'
                        : 'hover:bg-slate-800/50 text-slate-300'
                    }`}
                  >
                    <div className="min-w-0 pr-2">
                      <div className="flex items-center gap-1.5">
                        <span className="font-mono text-xs font-bold text-cyan-300">
                          {route.route_id}
                        </span>
                        <span
                          className="h-1.5 w-1.5 rounded-full"
                          style={{ backgroundColor: conf.color, boxShadow: `0 0 6px ${conf.color}` }}
                        />
                        {route.recommendation && (
                          <Sparkles className="h-3 w-3 text-violet-400" title={route.recommendation.type} />
                        )}
                      </div>
                      <p className="truncate text-xs font-medium text-white">
                        {route.route_name}
                      </p>
                      <p className="text-[10px] text-slate-400">
                        {route.total_trips || 0} trips &bull; {route.stop_count || 0} stops &bull; {route.coverage_km || 0} km
                      </p>
                    </div>
                    <span
                      className={`shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-semibold ${conf.badge}`}
                    >
                      {route.performance}
                    </span>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Floating Toggle for Sidebar when Closed */}
        {!sidebarOpen && (
          <button
            onClick={() => setSidebarOpen(true)}
            className="absolute top-4 right-4 z-10 flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-slate-900/90 px-3 py-2 text-xs font-semibold text-slate-200 shadow-xl backdrop-blur-md hover:bg-slate-800 hover:text-white"
          >
            <ChevronLeft className="h-4 w-4" />
            <span>Show Route List ({routes.length})</span>
          </button>
        )}
      </div>
    </div>
  );
}
