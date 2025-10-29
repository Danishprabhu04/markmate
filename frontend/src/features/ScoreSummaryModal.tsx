import { motion } from 'framer-motion';
import { FileSpreadsheet, FileText, X } from 'lucide-react';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Separator } from '@/components/ui/separator';
import { Question } from '@/types/supabase';

type ScoreSummaryModalProps = {
  isOpen: boolean;
  onClose: () => void;
  questions: Question[];
  studentScriptName: string;
  answerKeyName: string;
};

export const ScoreSummaryModal = ({
  isOpen,
  onClose,
  questions,
  studentScriptName,
  answerKeyName,
}: ScoreSummaryModalProps) => {
  const totalMarks = questions.reduce((sum, q) => sum + q.marks_awarded, 0);
  const maxTotalMarks = questions.reduce((sum, q) => sum + q.max_marks, 0);
  const overallPercentage = maxTotalMarks > 0 ? Math.round((totalMarks / maxTotalMarks) * 100) : 0;
  const averageMatch = questions.length > 0
    ? Math.round(questions.reduce((sum, q) => sum + q.match_percentage, 0) / questions.length)
    : 0;

  const handleDownloadPDF = () => {
    console.log('Downloading PDF report...');
  };

  const handleDownloadExcel = () => {
    console.log('Downloading Excel report...');
  };

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="text-2xl flex items-center justify-between">
            Evaluation Summary
            <Button variant="ghost" size="icon" onClick={onClose}>
              <X className="h-5 w-5" />
            </Button>
          </DialogTitle>
        </DialogHeader>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="space-y-6"
        >
          <div className="grid grid-cols-2 gap-4">
            <Card>
              <CardContent className="p-4">
                <p className="text-sm text-muted-foreground mb-1">Student Script</p>
                <p className="font-semibold truncate">{studentScriptName}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-sm text-muted-foreground mb-1">Answer Key</p>
                <p className="font-semibold truncate">{answerKeyName}</p>
              </CardContent>
            </Card>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <Card className="bg-gradient-to-br from-blue-50 to-blue-100 border-blue-200">
              <CardContent className="p-4 text-center">
                <p className="text-sm text-muted-foreground mb-1">Total Questions</p>
                <p className="text-3xl font-bold text-blue-700">{questions.length}</p>
              </CardContent>
            </Card>

            <Card className="bg-gradient-to-br from-green-50 to-green-100 border-green-200">
              <CardContent className="p-4 text-center">
                <p className="text-sm text-muted-foreground mb-1">Total Score</p>
                <p className="text-3xl font-bold text-green-700">
                  {totalMarks}/{maxTotalMarks}
                </p>
              </CardContent>
            </Card>

            <Card className="bg-gradient-to-br from-cyan-50 to-cyan-100 border-cyan-200">
              <CardContent className="p-4 text-center">
                <p className="text-sm text-muted-foreground mb-1">Percentage</p>
                <p className="text-3xl font-bold text-cyan-700">{overallPercentage}%</p>
              </CardContent>
            </Card>

            <Card className="bg-gradient-to-br from-amber-50 to-amber-100 border-amber-200">
              <CardContent className="p-4 text-center">
                <p className="text-sm text-muted-foreground mb-1">Avg Match</p>
                <p className="text-3xl font-bold text-amber-700">{averageMatch}%</p>
              </CardContent>
            </Card>
          </div>

          <Separator />

          <div className="space-y-3">
            <h3 className="font-semibold text-lg">Question-wise Breakdown</h3>
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {questions.map((question, index) => (
                <motion.div
                  key={question.id}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.05 }}
                >
                  <Card>
                    <CardContent className="p-4">
                      <div className="flex items-center justify-between">
                        <div className="flex-1">
                          <p className="font-medium">Question {question.question_number}</p>
                          <p className="text-sm text-muted-foreground line-clamp-1">
                            {question.student_answer}
                          </p>
                        </div>
                        <div className="flex items-center space-x-4 ml-4">
                          <div className="text-right">
                            <p className="text-sm text-muted-foreground">Match</p>
                            <p className="font-semibold">{question.match_percentage}%</p>
                          </div>
                          <div className="text-right">
                            <p className="text-sm text-muted-foreground">Marks</p>
                            <p className="font-semibold">
                              {question.marks_awarded}/{question.max_marks}
                            </p>
                          </div>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                </motion.div>
              ))}
            </div>
          </div>

          <Separator />

          <div className="flex items-center justify-end space-x-3">
            <Button variant="outline" onClick={handleDownloadExcel} className="space-x-2">
              <FileSpreadsheet className="h-4 w-4" />
              <span>Download Excel</span>
            </Button>
            <Button onClick={handleDownloadPDF} className="space-x-2">
              <FileText className="h-4 w-4" />
              <span>Download PDF</span>
            </Button>
          </div>
        </motion.div>
      </DialogContent>
    </Dialog>
  );
};
