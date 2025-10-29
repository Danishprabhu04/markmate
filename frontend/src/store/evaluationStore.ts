import { create } from 'zustand';
import { EvaluationSession, Question } from '@/lib/supabase';

type UploadedFile = {
  file: File;
  name: string;
  size: number;
  progress: number;
  status: 'pending' | 'uploading' | 'completed' | 'error';
};

type EvaluationStore = {
  studentScript: UploadedFile | null;
  answerKey: UploadedFile | null;
  currentSession: EvaluationSession | null;
  questions: Question[];
  viewMode: 'compare' | 'text-only';
  isDarkMode: boolean;

  setStudentScript: (file: UploadedFile | null) => void;
  setAnswerKey: (file: UploadedFile | null) => void;
  updateFileProgress: (type: 'student' | 'key', progress: number) => void;
  setCurrentSession: (session: EvaluationSession | null) => void;
  setQuestions: (questions: Question[]) => void;
  updateQuestion: (questionId: string, updates: Partial<Question>) => void;
  toggleViewMode: () => void;
  toggleDarkMode: () => void;
  resetEvaluation: () => void;
};

export const useEvaluationStore = create<EvaluationStore>((set) => ({
  studentScript: null,
  answerKey: null,
  currentSession: null,
  questions: [],
  viewMode: 'compare',
  isDarkMode: false,

  setStudentScript: (file) => set({ studentScript: file }),

  setAnswerKey: (file) => set({ answerKey: file }),

  updateFileProgress: (type, progress) =>
    set((state) => ({
      [type === 'student' ? 'studentScript' : 'answerKey']: state[type === 'student' ? 'studentScript' : 'answerKey']
        ? { ...state[type === 'student' ? 'studentScript' : 'answerKey']!, progress }
        : null,
    })),

  setCurrentSession: (session) => set({ currentSession: session }),

  setQuestions: (questions) => set({ questions }),

  updateQuestion: (questionId, updates) =>
    set((state) => ({
      questions: state.questions.map((q) =>
        q.id === questionId ? { ...q, ...updates } : q
      ),
    })),

  toggleViewMode: () =>
    set((state) => ({
      viewMode: state.viewMode === 'compare' ? 'text-only' : 'compare',
    })),

  toggleDarkMode: () => set((state) => ({ isDarkMode: !state.isDarkMode })),

  resetEvaluation: () =>
    set({
      studentScript: null,
      answerKey: null,
      currentSession: null,
      questions: [],
    }),
}));
