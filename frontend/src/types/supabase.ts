import { createClient } from '@supabase/supabase-js';

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL;
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY;

if (!supabaseUrl || !supabaseAnonKey) {
  throw new Error('Missing Supabase environment variables');
}

export const supabase = createClient(supabaseUrl, supabaseAnonKey);

export type EvaluationSession = {
  id: string;
  user_id: string;
  student_script_name: string;
  answer_key_name: string;
  total_questions: number;
  total_marks: number;
  max_marks: number;
  accuracy_score: number;
  status: 'uploading' | 'extracting' | 'evaluating' | 'completed';
  created_at: string;
  updated_at: string;
};

export type Question = {
  id: string;
  session_id: string;
  question_number: number;
  student_answer: string;
  answer_key: string;
  marks_awarded: number;
  max_marks: number;
  match_percentage: number;
  highlights: HighlightSegment[];
  created_at: string;
};

export type HighlightSegment = {
  text: string;
  type: 'match' | 'mismatch' | 'missing';
  start: number;
  end: number;
};
