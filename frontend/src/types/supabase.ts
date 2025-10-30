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

// Backend API types
export type AnswerKeyResponse = {
  answer_key_id: string;
  filename: string;
  status: string;
  metadata: {
    title?: string;
    subject?: string;
    exam_type?: string;
    difficulty_level?: string;
  };
  questions_extracted: number;
  questions: AnswerKeyQuestion[];
};

export type AnswerKeyQuestion = {
  question_number: number;
  question_text: string;
  answer: string;
  max_marks: number;
  marks: number;
};

export type AnswerScriptResponse = {
  script_id: string;
  filename: string;
  answer_key_id: string;
  student_info: {
    student_id: string;
    student_name: string;
  };
  status: string;
};

export type ProcessResponse = {
  script_id: string;
  task_id: string;
  status: string;
  message: string;
  pipeline: string;
};

export type ResultsResponse = {
  script_id: string;
  exam_title: string;
  student_info: {
    student_id: string;
    student_name: string;
  };
  status: string;
  answer_key: {
    questions: AnswerKeyQuestion[];
    filename: string;
  };
  evaluation_summary: any;
  results: StudentAnswer[];
  validation_ready: boolean;
  processed_at: string;
};

export type StudentAnswer = {
  question_number: number;
  student_id: string;
  student_answer: string;
  original_text: string;
  ai_score: number;
  final_score: number;
  matches_found: string[];
  mismatches_found: string[];
  evaluation_feedback: string;
  teacher_override?: {
    score: number;
    feedback: string;
    overridden_at: string;
    overridden_by: string;
  };
  created_at: string;
  updated_at: string;
};
