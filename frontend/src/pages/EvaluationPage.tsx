import React from 'react';
import { motion } from 'framer-motion';
import { ClipboardCheck, Trophy, BadgeInfo } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { useEvaluationStore } from '@/store/evaluationStore';
import { EvaluationTable } from '@/features/EvaluationTable';
import { useNavigate } from 'react-router-dom';

export const EvaluationPage: React.FC = () => {
  const navigate = useNavigate();
  const { questions, updateQuestion } = useEvaluationStore();

  const handleUpdateMarks = (questionId: string, marks: number) => {
    updateQuestion(questionId, { marks_awarded: marks });
  };

  const handleFinalize = () => {
    navigate('/results');
  };

  if (questions.length === 0) {
    return (
      <div className="max-w-7xl mx-auto px-6 py-8 space-y-12">
        <div className="text-center space-y-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
          >
            <div className="inline-flex items-center justify-center w-20 h-20 bg-amber-100 dark:bg-amber-900/20 rounded-full border-2 border-amber-500/20">
              <BadgeInfo className="h-10 w-10 text-amber-600 dark:text-amber-400" />
            </div>
            <div className="space-y-4">
              <h1 className="text-3xl font-bold font-mono bg-gradient-to-r from-foreground to-foreground/70 bg-clip-text text-transparent">
                NO QUESTIONS AVAILABLE
              </h1>
              <p className="text-muted-foreground font-mono max-w-2xl mx-auto">
                It looks like there are no questions to evaluate. Please go back to the upload page and start the evaluation process.
              </p>
            </div>
            <Button onClick={() => navigate('/upload')} size="lg" className="font-mono bg-gradient-to-r from-primary to-purple-600 hover:from-primary/90 hover:to-purple-600/90">
              GO BACK TO UPLOAD
            </Button>
          </motion.div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-6 py-8 space-y-12">
      <div className="text-center space-y-2">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          <h1 className="text-4xl font-bold font-mono bg-gradient-to-r from-foreground via-foreground to-foreground/70 bg-clip-text text-transparent">
            MARKS EVALUATION
          </h1>
          <p className="text-muted-foreground font-mono text-lg">
            Review and adjust marks for each question
          </p>
        </motion.div>
      </div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.2 }}
      >
        <Card className="border-2 border-primary/20 bg-card/80 backdrop-blur-sm shadow-xl">
          <div className="bg-primary/5 px-6 py-4 border-b border-primary/20 flex items-center justify-between">
            <div>
              <h2 className="text-xl font-bold font-mono text-foreground">QUESTION EVALUATION</h2>
              <p className="text-muted-foreground font-mono text-sm">
                Fine-tune marks based on your assessment criteria
              </p>
            </div>
            <Button
              size="lg"
              onClick={handleFinalize}
              className="space-x-2 bg-gradient-to-r from-primary to-purple-600 hover:from-primary/90 hover:to-purple-600/90"
            >
              <Trophy className="h-5 w-5" />
              <span>FINALIZE MARKS</span>
            </Button>
          </div>

          <div className="p-6">
            <EvaluationTable questions={questions} onUpdateMarks={handleUpdateMarks} />
          </div>
        </Card>
      </motion.div>
    </div>
  );
};
