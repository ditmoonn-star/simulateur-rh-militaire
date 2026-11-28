export interface Person {
  id: number;
  matricule: string;
  last_name: string;
  first_name: string;
  birth_date: string;
  incorporation_date: string;
  branch: string;
  specialty: string;
  status: string;
  rank_code: string;
  rank_date: string;
  unit_id: number | null;
  position_id: number | null;
  position_start_date: string | null;
  personal_number: string;
  email: string;
  phone: string;
  notes: string;
  unit_name: string | null;
  position_title: string | null;
  rank_label?: string;
}

export interface CareerEvent {
  id: number;
  event_date: string;
  event_type: string;
  title: string;
  description: string;
  extra: Record<string, unknown>;
}

export interface Evaluation {
  id: number;
  eval_date: string;
  score: number;
  evaluator: string;
  comment: string;
}

export interface TrainingEnrollment {
  id: number;
  training_id: number;
  training_name: string;
  start_date: string;
  end_date: string;
  status: string;
}

export interface PersonDetail extends Person {
  events: CareerEvent[];
  evaluations: Evaluation[];
  trainings: TrainingEnrollment[];
  superior: { id: number; name: string; rank: string } | null;
  years_of_service: number;
  grade_seniority: number;
  age: number;
}

export interface UnitNode {
  id: number;
  name: string;
  unit_type: string;
  parent_id: number | null;
  garrison: string;
  theoretical_strength: number;
  real_strength: number;
  commander: { id: number; name: string; rank: string } | null;
  children: UnitNode[];
}

export interface UnitInfo extends Omit<UnitNode, "children"> {
  real_strength_recursive: number;
}

export interface UnitDetail extends UnitInfo {
  members: {
    id: number;
    matricule: string;
    name: string;
    rank: string;
    position: string | null;
    status: string;
  }[];
  positions: {
    id: number;
    title: string;
    min_rank_level: number;
    is_command: boolean;
    holder_id: number | null;
  }[];
  journal: { entry_date: string; category: string; message: string }[];
}

export interface RankDef {
  code: string;
  category: string;
  category_label: string;
  level: number;
  labels: Record<string, string>;
}

export interface PositionItem {
  id: number;
  title: string;
  unit_id: number;
  unit_name: string | null;
  min_rank_level: number;
  is_command: boolean;
  start_date: string | null;
  end_date: string | null;
  holder: Person | null;
}

export interface PromotionRequest {
  id: number;
  person_id: number;
  from_rank: string;
  to_rank: string;
  request_date: string;
  scheduled_date: string | null;
  status: string;
  decision_date: string | null;
  comment: string;
  person_name: string | null;
}

export interface EligiblePerson {
  person_id: number;
  matricule: string;
  name: string;
  branch: string;
  unit: string | null;
  status: string;
  current_rank: string;
  current_rank_label: string;
  target_rank: string;
  target_rank_label: string | null;
  eligible: boolean;
  blockers: string[];
  grade_years: number;
  service_years: number;
  avg_evaluation: number | null;
  quota_remaining: number;
}

export interface MutationRequest {
  id: number;
  person_id: number;
  from_unit_id: number | null;
  to_unit_id: number;
  new_position_id: number | null;
  reason: string;
  request_date: string;
  scheduled_date: string | null;
  status: string;
  decision_date: string | null;
  comment: string;
  person_name: string | null;
}

export interface DashboardStats {
  game_date: string;
  total: number;
  candidates: number;
  officiers: number;
  sous_officiers: number;
  militaires_rang: number;
  by_rank: { rank: string; count: number }[];
  by_category: { category: string; code: string; count: number }[];
  by_branch: { branch: string; count: number }[];
  by_specialty: { specialty: string; count: number }[];
  by_unit: { unit: string; count: number }[];
  by_status: Record<string, number>;
  vacant_positions: number;
  total_positions: number;
  pending_promotions: number;
  pending_mutations: number;
  in_training: number;
  snapshots: {
    date: string;
    total: number;
    officiers: number;
    sous_officiers: number;
    militaires_rang: number;
  }[];
}

export interface JournalEntry {
  id: number;
  entry_date: string;
  category: string;
  message: string;
  person_id: number | null;
  unit_id: number | null;
}

export interface SimulationState {
  current_date: string;
  speed: number;
  paused: boolean;
  auto_promotion: boolean;
}

export interface SettingsPayload {
  rules: {
    min_grade_seniority: Record<string, number>;
    min_service_years: number;
    min_evaluation: number;
    require_training: boolean;
    quotas_per_year: Record<string, number>;
  };
  simulation: {
    retirement_age: number;
    monthly_recruits: number;
    auto_promotion?: boolean;
  };
}

export interface TrainingDef {
  id: number;
  name: string;
  specialty: string;
  duration_days: number;
  description: string;
}

export const STATUS_LABELS: Record<string, string> = {
  en_activite: "En activité",
  en_formation: "En formation",
  en_mutation: "En mutation",
  en_disponibilite: "En disponibilité",
  en_attente: "En attente d'affectation",
  en_retraite: "En retraite",
};

export const UNIT_TYPE_LABELS: Record<string, string> = {
  etat_major: "État-major",
  regiment: "Régiment",
  bataillon: "Bataillon",
  compagnie: "Compagnie",
  section: "Section",
  groupe: "Groupe",
};

export const PROMO_STATUS_LABELS: Record<string, string> = {
  proposee: "Proposée",
  programmee: "Programmée",
  validee: "Validée",
  refusee: "Refusée",
};

export const MUT_STATUS_LABELS: Record<string, string> = {
  en_attente: "En attente",
  programmee: "Programmée",
  executee: "Exécutée",
  refusee: "Refusée",
};
