import React from 'react';
import { motion } from 'framer-motion';
import { Trophy, FileText, Target, TrendingUp, ArrowRight, Home, RotateCcw } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { useEvaluationStore } from '@/store/evaluationStore';
import { ScoreSummaryModal } from '@/features/ScoreSummaryModal';
import { useNavigate } from 'react-router-dom';

export const ResultsPage: React.FC = () => {
  const navigate = useNavigate();
  const { questions, studentScript, answerKey, currentSession } = useEvaluationStore();
  const [showModal, setShowModal] = React.useState(false);

  const totalMarks = questions.reduce((sum, q) => sum + q.marks_awarded, 0);
  const maxMarks = questions.reduce((sum, q) => sum + q.max_marks, 0);
  const percentage = maxMarks > 0 ? (totalMarks / maxMarks) * 100 : 0;

  const handleNewEvaluation = () => {
    navigate('/upload');
  };

  const handleHome = () => {
    navigate('/');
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
            <div className="inline-flex items-center justify-center w-20 h-20 bg-muted rounded-full border-2 border-muted">
              <FileText className="h-10 w-10 text-muted-foreground" />
            </div>
            <div className="space-y-4">
              <h1 className="text-3xl font-bold font-mono bg-gradient-to-r from-foreground to-foreground/70 bg-clip-text text-transparent">
                NO RESULTS AVAILABLE
              </h1>
              <p className="text-muted-foreground font-mono max-w-2xl mx-auto">
                There are no evaluation results to display. Please complete the evaluation process first.
              </p>
            </div>
            <Button onClick={() => navigate('/upload')} size="lg" className="font-mono bg-gradient-to-r from-primary to-purple-600 hover:from-primary/90 hover:to-purple-600/90">
              START NEW EVALUATION
            </Button>
          </motion.div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-6 py-8 space-y-12">
      <div className="text-center space-y-4">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          <div className="terminal-success text-3xl font-bold">
            ✓ EVALUATION COMPLETE
          </div>
          <p className="text-muted-foreground font-mono text-lg">
            Final marks calculated and ready for review
          </p>
        </motion.div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-6">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.3 }}
        >
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                Total Score
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">{totalMarks}/{maxMarks}</div>
              <p className="text-sm text-muted-foreground mt-1">
                {percentage.toFixed(1)}% overall
              </p>
            </CardContent>
          </Card>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.4 }}
        >
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                Questions
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">{questions.length}</div>
              <p className="text-sm text-muted-foreground mt-1">
                Fully evaluated
              </p>
            </CardContent>
          </Card>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.5 }}
        >
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                Average Match
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">
                {currentSession ? Math.round(currentSession.accuracy_score) : 0}%
              </div>
              <p className="text-sm text-muted-foreground mt-1">
                AI accuracy score
              </p>
            </CardContent>
          </Card>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.6 }}
        >
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                Grade
              </CardTitle>
            </CardHeader>
            <CardContent>
              <Badge variant={percentage >= 80 ? "default" : percentage >= 60 ? "secondary" : "destructive"} className="text-lg px-4 py-1">
                {percentage >= 90 ? 'A+' : percentage >= 80 ? 'A' : percentage >= 70 ? 'B' : percentage >= 60 ? 'C' : percentage >= 50 ? 'D' : 'F'}
              </Badge>
              <p className="text-sm text-muted-foreground mt-1">
                Letter grade
              </p>
            </CardContent>
          </Card>
        </motion.div>
      </div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.7 }}
      >
        <Card className="bg-gradient-to-r from-primary/5 to-secondary/5 border-primary/20">
          <CardContent className="p-8">
            <div className="text-center space-y-4">
              <div className="space-y-2">
                <h3 className="text-2xl font-semibold">Detailed Summary</h3>
                <p className="text-muted-foreground">
                  View comprehensive evaluation results and question breakdown
                </p>
              </div>
              <Button onClick={() => setShowModal(true)} size="lg" className="space-x-2 bg-gradient-to-r from-primary to-purple-600 hover:from-primary/90 hover:to-purple-600/90">
                <FileText className="h-5 w-5" />
                <span>VIEW SUMMARY</span>
                <ArrowRight className="h-5 w-5" />
              </Button>
            </div>

            <Separator className="my-6" />

            <div className="space-y-4">
              <div>
                <div className="flex justify-between text-sm mb-2">
                  <span className="text-muted-foreground">Overall Performance</span>
                  <span className="font-semibold">{percentage.toFixed(1)}%</span>
                </div>
                <Progress value={percentage} className="h-3" />
              </div>
            </div>
          </CardContent>
        </Card>
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.8 }}
        className="flex flex-col sm:flex-row gap-4 justify-center items-center"
      >
        <Button variant="outline" onClick={handleNewEvaluation} className="space-x-2 border-primary/30 hover:bg-primary/10">
          <RotateCcw className="h-5 w-5" />
          <span>NEW EVALUATION</span>
        </Button>
        <Button onClick={handleHome} className="space-x-2 bg-gradient-to-r from-primary to-purple-600 hover:from-primary/90 hover:to-purple-600/90">
          <Home className="h-5 w-5" />
          <span>BACK TO HOME</span>
        </Button>
      </motion.div>

      <ScoreSummaryModal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        questions={questions}
        studentScriptName={studentScript?.name || ''}
        answerKeyName={answerKey?.name || ''}
      />
    </div>
  );
};
