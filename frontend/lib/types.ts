/** Wire types mirroring the FastAPI responses. */

export interface GeoPoint {
  lat: number;
  lng: number;
}

export interface ScoreComponent {
  raw: unknown;
  norm: number;
  weight: number;
  contribution: number;
}

export interface MatchItem {
  rank: number;
  vehicle_id: string;
  carrier_id: string;
  carrier_name: string;
  carrier_company: string | null;
  carrier_rating: number;
  carrier_completed_trips: number;
  plate_number: string;
  v_type: string;
  make_model: string | null;
  vehicle_status: string;
  vehicle_location: GeoPoint;
  home_base: GeoPoint;
  total_score: number;
  score_breakdown: Record<string, ScoreComponent>;
  explanation: string[];
  deadhead_km: number;
  total_km: number;
  is_backhaul: boolean;
  empty_km_saved: number;
  co2_saved_kg?: number;
  suggested_price_uzs: number;
  eta_pickup: string | null;
  eta_delivery: string | null;
}

export interface MatchRunStats {
  candidates_evaluated: number;
  radius_km: number;
  elapsed_ms: number;
  filter_ms: number;
  score_ms: number;
  persist_ms: number;
  engine_version: string;
  weights_hash: string;
}

export interface MatchRunResponse {
  load_id: string;
  matches: MatchItem[];
  stats: MatchRunStats;
  weights: Record<string, number>;
  cached: boolean;
}

export interface LoadItem {
  id: string;
  shipper_id: string;
  shipper_name: string | null;
  title: string;
  description: string | null;
  c_type: string;
  weight_kg: number;
  volume_m3: number;
  allowed_v_types: string[];
  requires_adr: boolean;
  adr_class: string | null;
  temp_min_c: number | null;
  temp_max_c: number | null;
  pickup: GeoPoint;
  pickup_address: string;
  pickup_city: string;
  dropoff: GeoPoint;
  dropoff_address: string;
  dropoff_city: string;
  route_km: number;
  pickup_from: string;
  pickup_until: string;
  deliver_by: string;
  budget_min_uzs: number;
  budget_max_uzs: number;
  status: string;
  created_at: string;
  match_count: number;
}

export interface LoadListResponse {
  items: LoadItem[];
  count: number;
  next_cursor: string | null;
}

export interface FleetAssignmentResponse {
  pairs: [string, string][];
  total_empty_km_greedy: number;
  total_empty_km_optimized: number;
  improvement_pct: number;
  loads_considered: number;
  vehicles_considered: number;
  pairs_evaluated: number;
  assigned_count: number;
  solve_ms: number;
}
