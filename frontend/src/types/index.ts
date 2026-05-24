export interface LabelStat {
  label: "prefix" | "suffix" | "compound_verb";
  attempt_count: number;
  correct_count: number;
  error_rate: number;
}

export interface User {
  id: string;
  email: string;
  display_name: string;
  role: string;
}

export interface Profile {
  user_id: string;
  target_level: string;
  onboarding_done: boolean;
  exam_date: string | null;
  stats: LabelStat[];
}
