import React from 'react';
import { motion } from 'framer-motion';
import { FileSearch, ArrowRight, BadgeInfo } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Separator } from '@/components/ui/separator';
import { useEvaluationStore } from '@/store/evaluationStore';
import { ExtractedQuestionView } from '@/features/ExtractedQuestionView';
import { useNavigate } from 'react-router-dom';

export const ExtractionPage: React.FC = () => {
  const navigate = useNavigate();
  const { questions, currentSession, viewMode } = useEvaluationStore();

  const handleProceedToEvaluation = () => {
    navigate('/evaluation');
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
                NO QUESTIONS EXTRACTED
              </h1>
              <p className="text-muted-foreground font-mono max-w-2xl mx-auto">
                It looks like no questions were extracted. Please go back to the upload page and ensure you've uploaded and processed the files correctly.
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
            EXTRACTED QUESTIONS
          </h1>
          <p className="text-muted-foreground font-mono text-lg">
            Review extracted content and matching highlights
          </p>
        </motion.div>
      </div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.2 }}
      >
        <Card className="border-2 border-primary/20 bg-card/80 backdrop-blur-sm shadow-xl">
          <div className="bg-primary/5 px-6 py-4 border-b border-primary/20">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-xl font-bold font-mono text-foreground">QUESTION ANALYSIS</h2>
                <p className="text-muted-foreground font-mono text-sm">
                  Automated extraction and comparison results
                </p>
              </div>
              <div className="flex items-center space-x-4">
                <Badge variant="outline" className="text-base py-2 px-4 font-mono border-primary/30">
                  {questions.length} QUESTIONS
                </Badge>
                {currentSession && (
                  <Badge variant="default" className="text-base py-2 px-4 font-mono">
                    {Math.round(currentSession.accuracy_score)}% AVG MATCH
                  </Badge>
                )}
              </div>
            </div>
          </div>

          <div className="p-6">
            {currentSession && (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: 0.1 }}
                className="mb-6"
              >
                <div className="flex justify-between text-sm mb-2">
                  <span className="text-muted-foreground font-mono">Overall Accuracy</span>
                  <span className="font-semibold font-mono">{Math.round(currentSession.accuracy_score)}%</span>
                </div>
                <Progress value={currentSession.accuracy_score} className="h-3" />
              </motion.div>
            )}

            <Separator className="my-6" />

            <div className="space-y-6">
              {questions.map((question, index) => (
                <motion.div
                  key={question.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.5, delay: 0.1 * index }}
                >
                  <ExtractedQuestionView
                    question={question}
                    showComparison={viewMode === 'compare'}
                  />
                </motion.div>
              ))}
            </div>

            <Separator className="my-6" />

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.3 }}
              className="flex justify-center"
            >
              <Button
                size="lg"
                onClick={handleProceedToEvaluation}
                className="space-x-3 bg-gradient-to-r from-primary to-purple-600 hover:from-primary/90 hover:to-purple-600/90"
              >
                <FileSearch className="h-5 w-5" />
                <span>PROCEED TO EVALUATION</span>
                <ArrowRight className="h-5 w-5" />
              </Button>
            </motion.div>
          </div>
        </Card>
      </motion.div>
    </div>
  );
};
