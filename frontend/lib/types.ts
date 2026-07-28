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
  /** Deadhead per placed load — the like-for-like comparison. */
  avg_empty_km_greedy: number;
  avg_empty_km_optimized: number;
  improvement_pct: number;
  loads_considered: number;
  vehicles_considered: number;
  pairs_evaluated: number;
  assigned_count: number;
  greedy_assigned_count: number;
  solve_ms: number;
}

export interface TradeQuote {
  listing_id: string;
  seller_id: string;
  seller_name: string;
  title: string;
  category: string;
  city: string;
  unit: string;
  unit_price_uzs: number;
  available_quantity: number;
  matched_quantity: number;
  distance_km: number;
  goods_cost_uzs: number;
  logistics_cost_uzs: number;
  total_landed_uzs: number;
  score: number;
  score_breakdown: Record<string, ScoreComponent>;
  suggested_vehicle_id: string | null;
  suggested_vehicle_plate: string | null;
  suggested_vehicle_type: string | null;
  is_backhaul: boolean;
}

export interface TradeQuotesResponse {
  request_id: string;
  quotes: TradeQuote[];
  count: number;
  comparison: {
    naive_nearest_seller: { city: string | null; distance_km: number | null; landed_uzs: number | null };
    bundled_best: { city: string | null; distance_km: number | null; landed_uzs: number | null };
    saving_uzs: number;
    saving_pct: number;
  };
}

export interface TradeRequestItem {
  id: string;
  category: string;
  quantity: number;
  unit: string;
  max_unit_price_uzs: number;
  delivery_city: string;
  delivery_location: GeoPoint;
  needed_by: string;
  status: string;
  buyer_name: string;
  buyer_company: string | null;
}

export interface TradeListingItem {
  id: string;
  title: string;
  category: string;
  quantity: number;
  unit: string;
  unit_price_uzs: number;
  city: string;
  location: GeoPoint;
  available_from: string;
  available_until: string;
  status: string;
  seller_name: string;
  seller_company: string | null;
  seller_rating: number;
}

export interface BidItem {
  id: string;
  amount_uzs: number;
  message: string | null;
  status: string;
  created_at: string;
  parent_bid_id: string | null;
  carrier_name: string;
  carrier_company: string | null;
  carrier_rating: number;
  plate_number: string;
  v_type: string;
}

export interface TripItem {
  id: string;
  status: string;
  agreed_price_uzs: number;
  planned_km: number;
  actual_km: number | null;
  empty_km_saved: number;
  co2_saved_kg: number;
  started_at: string | null;
  completed_at: string | null;
  load: {
    id: string;
    title: string;
    pickup_city: string;
    dropoff_city: string;
    route_km: number;
    pickup: GeoPoint | null;
    dropoff: GeoPoint | null;
  };
  vehicle: {
    id: string;
    plate_number: string;
    v_type: string;
    location: GeoPoint | null;
  };
  carrier: { name: string; company: string | null };
}

export interface TripEvent {
  status: string;
  note: string | null;
  photo_url: string | null;
  created_at: string;
  location: GeoPoint | null;
}

export interface TrailPoint {
  lat: number;
  lng: number;
  speed_kmh: number | null;
  heading: number | null;
  recorded_at: string;
}

export interface TripDetail extends TripItem {
  events: TripEvent[];
  trail: TrailPoint[];
  progress: { travelled_km: number; remaining_km: number; percent: number } | null;
}

export interface VehicleItem {
  id: string;
  plate_number: string;
  make_model: string | null;
  v_type: string;
  capacity_kg: number;
  volume_m3: number;
  status: string;
  location: GeoPoint | null;
  home_base: GeoPoint | null;
  location_updated_at: string | null;
  carrier: { id: string; name: string; company: string | null; rating: number };
  current_trip: { id: string; status: string; from: string; to: string } | null;
}
