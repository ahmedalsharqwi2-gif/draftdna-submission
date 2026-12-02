/* eslint-disable */
/**
 * GENERATED FILE - do not edit by hand.
 * Source of truth: analytics/schemas.py (frozen) and apps/api/main.py DTOs.
 * analytics version: 0.2.0
 * Regenerate: python3 packages/contracts/generate_ts.py
 *
 * Numeric constraints from the Pydantic models are documented in JSDoc
 * only; TypeScript cannot enforce them. Validate at the boundary if needed.
 */

// ---- Enums ----

export type DataSourceType = "synthetic" | "user_file" | "grid" | "riot_api" | "public_dataset";

export type Role = "top" | "jungle" | "mid" | "bot" | "support";

export type Side = "blue" | "red";

// ---- Canonical schemas (analytics/schemas.py) ----

export interface Tournament {
  tournament_id: string;
  name: string;
  source_type: DataSourceType;
}

export interface Series {
  series_id: string;
  tournament_id: string;
  team_a_id: string;
  team_b_id: string;
  /** >= 1; <= 7 */
  best_of: number;
  fearless?: boolean;
}

export interface Team {
  team_id: string;
  name: string;
  is_synthetic?: boolean;
}

export interface Player {
  player_id: string;
  handle: string;
  team_id: string;
  primary_role: Role;
}

export interface Champion {
  champion_id: string;
  name: string;
  roles: Role[];
  tags?: string[];
}

export interface PatchMetadata {
  patch: string;
  objectives: string[];
  released?: string | null;
}

export interface Match {
  match_id: string;
  series_id: string;
  /** >= 1 */
  game_number: number;
  patch: string;
  played_at: string;
  /** > 0 */
  duration_s?: number | null;
  blue_team_id: string;
  red_team_id: string;
  winner_team_id?: string | null;
  source_type: DataSourceType;
}

export interface PlayerMatchStats {
  match_id: string;
  player_id: string;
  team_id: string;
  role: Role;
  champion_id: string;
  /** >= 0 */
  kills?: number | null;
  /** >= 0 */
  deaths?: number | null;
  /** >= 0 */
  assists?: number | null;
  /** >= 0 */
  gold?: number | null;
  /** >= 0 */
  damage_to_champions?: number | null;
  /** >= 0 */
  vision_score?: number | null;
}

export interface DraftEvent {
  match_id: string;
  /** >= 1; <= 20 */
  order: number;
  team_id: string;
  action: string;
  champion_id: string;
}

export interface ObjectiveEvent {
  match_id: string;
  /** >= 0 */
  t_s: number;
  team_id: string;
  objective: string;
}

export interface PositionEvent {
  match_id: string;
  /** >= 0 */
  t_s: number;
  player_id: string;
  /** >= 0; <= 1 */
  x: number;
  /** >= 0; <= 1 */
  y: number;
}

export interface GoldSnapshot {
  match_id: string;
  /** >= 0 */
  t_s: number;
  team_id: string;
  /** >= 0 */
  gold: number;
}

export interface VisionEvent {
  match_id: string;
  /** >= 0 */
  t_s: number;
  player_id: string;
  kind: string;
  /** >= 0; <= 1 */
  x: number;
  /** >= 0; <= 1 */
  y: number;
}

export interface EvidenceReference {
  evidence_id: string;
  kind: string;
  match_id: string;
  ref: string;
  note?: string;
}

export interface ScoutingReport {
  report_id: string;
  target_team_id: string;
  dataset_fingerprint: string;
  analytics_version: string;
  findings: string[];
  evidence_ids: string[];
}

export interface DraftSession {
  session_id: string;
  series_id: string;
  fearless: boolean;
  used_champions?: string[];
}

export interface DraftRecommendation {
  session_id: string;
  champion_id: string;
  action: string;
  score: number;
  is_heuristic_not_probability?: boolean;
  evidence_ids: string[];
  caveats?: string[];
}

export interface CoachDecision {
  decision_id: string;
  session_id: string;
  recommendation_ref?: string | null;
  decision: string;
  rationale: string;
}

// ---- API DTOs (apps/api/main.py) ----

export interface Health {
  status: string;
  analytics_version: string;
  scouting_mock: boolean;
  draft_mock: boolean;
}

export interface DatasetInfo {
  /** SYNTHETIC or USER_FILE */
  label: string;
  source_type: DataSourceType;
  fingerprint: string;
  counts: Record<string, number>;
}

export interface IngestResponse {
  label: string;
  status: string;
  errors: number;
  warnings: number;
  rows_rejected: number;
  report: Record<string, unknown>;
  originals_intact: boolean;
}

export interface QualityIssue {
  /** error | warning */
  severity: string;
  code: string;
  message: string;
  ref?: string;
}

export interface QualityReport {
  analytics_version: string;
  dataset_fingerprint: string;
  source_type: string;
  counts: Record<string, number>;
  errors: number;
  warnings: number;
  /** pass | warn | fail */
  status: string;
  issues: QualityIssue[];
  unsupported_metrics?: string[];
  rows_rejected?: number | null;
}

export interface SessionCreate {
  series_id: string;
  fearless?: boolean;
}

export interface SessionUpdate {
  used_champions: string[];
}

export interface DecisionCreate {
  recommendation_ref?: string | null;
  decision: string;
  rationale: string;
}

// ---- /quality, /briefing and /analyst response models ----

export interface Briefing {
  briefing_id: string;
  team_id: string;
  team_name: string;
  opponent_id: string;
  source_type: string;
  synthetic: boolean;
  dataset_fingerprint: string;
  analytics_version: string;
  scouting_report_id: string;
  claims: BriefingClaim[];
  evidence: Record<string, EvidenceItem>;
  notices: string[];
}

export interface BriefingClaim {
  claim_id: string;
  section: string;
  text: string;
  label: string;
  evidence_ids?: string[];
  caveats?: string[];
}

export interface EvidenceItem {
  evidence_id: string;
  match_id?: string;
  kind?: string;
  note?: string;
}

export interface Explanation {
  mode?: string;
  team_id?: string;
  is_synthetic?: boolean;
  claims?: AnalystClaim[];
  notes?: string[];
  rejected?: string[];
}

export interface AnalystClaim {
  text: string;
  evidence_ids?: string[];
  caveats?: string[];
}

export interface RosterFit {
  team_id: string;
  team_name: string;
  is_synthetic: boolean;
  players: PlayerFit[];
  roles_covered: string[];
  roles_missing: string[];
  caveats: string[];
  evidence_ids: string[];
  rosterfit_version?: string;
  analytics_version?: string;
}

export interface PlayerFit {
  player_id: string;
  handle: string;
  primary_role: string;
  games: number;
  wins: number;
  win_rate?: number | null;
  role_consistency?: number | null;
  off_role_games?: number;
  pool?: PoolEntry[];
  pool_size?: number;
  top_champion_share?: number | null;
  effective_pool_size?: number | null;
  role_eligible_pick_rate?: number | null;
  tag_affinity?: Record<string, number>;
  avg_damage?: number | null;
  avg_damage_share?: number | null;
  avg_vision?: number | null;
  avg_deaths?: number | null;
  labels?: Record<string, string>;
  exploratory?: boolean;
  caveats?: string[];
  evidence_ids?: string[];
}

export interface PoolEntry {
  champion_id: string;
  games: number;
  wins: number;
  win_rate?: number | null;
  avg_kills?: number | null;
  avg_deaths?: number | null;
  avg_assists?: number | null;
  evidence_ids?: string[];
}

export interface ChampionFit {
  player_id: string;
  handle: string;
  champion_id: string;
  fit_index: number;
  label?: string;
  is_heuristic_not_probability?: boolean;
  components: ChampionFitComponent[];
  games_on_champion: number;
  evidence_ids: string[];
  caveats?: string[];
  note?: string;
}

export interface ChampionFitComponent {
  name: string;
  value?: number | null;
  weight: number;
  note?: string;
}

export interface WeaknessFinding {
  finding_id: string;
  team_id: string;
  rule: string;
  title: string;
  text: string;
  label?: string;
  severity: number;
  sample_size: number;
  exploratory: boolean;
  metrics?: Record<string, number | null>;
  threshold: string;
  evidence_ids: string[];
  match_ids: string[];
  caveats?: string[];
}

export interface WeaknessReport {
  report_id: string;
  team_id: string;
  team_name: string;
  source_type: string;
  synthetic: boolean;
  dataset_fingerprint: string;
  analytics_version: string;
  weakness_version?: string;
  findings: WeaknessFinding[];
  not_computable: string[];
  evidence: Record<string, EvidenceItem>;
  notices: string[];
}
