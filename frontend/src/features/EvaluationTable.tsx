import { useState } from 'react';
import { motion } from 'framer-motion';
import { Pencil, Check, X } from 'lucide-react';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Question } from '@/types/supabase';

type EvaluationTableProps = {
  questions: Question[];
  onUpdateMarks: (questionId: string, marks: number) => void;
};

export const EvaluationTable = ({ questions, onUpdateMarks }: EvaluationTableProps) => {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editValue, setEditValue] = useState<number>(0);

  const handleEdit = (question: Question) => {
    setEditingId(question.id);
    setEditValue(question.marks_awarded);
  };

  const handleSave = (questionId: string) => {
    onUpdateMarks(questionId, editValue);
    setEditingId(null);
  };

  const handleCancel = () => {
    setEditingId(null);
  };

  const totalMarks = questions.reduce((sum, q) => sum + q.marks_awarded, 0);
  const maxTotalMarks = questions.reduce((sum, q) => sum + q.max_marks, 0);
  const overallPercentage = maxTotalMarks > 0 ? Math.round((totalMarks / maxTotalMarks) * 100) : 0;

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.5 }}
      className="space-y-4"
    >
      <div className="rounded-lg border overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow className="bg-accent/50">
              <TableHead className="w-24">Question</TableHead>
              <TableHead className="min-w-[200px]">Student Answer</TableHead>
              <TableHead className="min-w-[200px]">Expected Answer</TableHead>
              <TableHead className="w-32 text-center">Match %</TableHead>
              <TableHead className="w-32 text-center">Marks</TableHead>
              <TableHead className="w-24 text-center">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {questions.map((question, index) => (
              <motion.tr
                key={question.id}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.05 }}
                className="hover:bg-accent/20"
              >
                <TableCell className="font-medium">Q{question.question_number}</TableCell>
                <TableCell>
                  <p className="text-sm line-clamp-2">{question.student_answer}</p>
                </TableCell>
                <TableCell>
                  <p className="text-sm line-clamp-2 text-muted-foreground">{question.answer_key}</p>
                </TableCell>
                <TableCell className="text-center">
                  <Badge variant={question.match_percentage >= 70 ? 'default' : 'destructive'}>
                    {question.match_percentage}%
                  </Badge>
                </TableCell>
                <TableCell className="text-center">
                  {editingId === question.id ? (
                    <Input
                      type="number"
                      value={editValue}
                      onChange={(e) => setEditValue(Number(e.target.value))}
                      max={question.max_marks}
                      min={0}
                      className="w-20 h-8"
                      autoFocus
                    />
                  ) : (
                    <span className="font-semibold">
                      {question.marks_awarded}/{question.max_marks}
                    </span>
                  )}
                </TableCell>
                <TableCell className="text-center">
                  {editingId === question.id ? (
                    <div className="flex items-center justify-center space-x-1">
                      <Button size="icon" variant="ghost" className="h-7 w-7" onClick={() => handleSave(question.id)}>
                        <Check className="h-4 w-4 text-green-600" />
                      </Button>
                      <Button size="icon" variant="ghost" className="h-7 w-7" onClick={handleCancel}>
                        <X className="h-4 w-4 text-red-600" />
                      </Button>
                    </div>
                  ) : (
                    <Button size="icon" variant="ghost" className="h-7 w-7" onClick={() => handleEdit(question)}>
                      <Pencil className="h-4 w-4" />
                    </Button>
                  )}
                </TableCell>
              </motion.tr>
            ))}
          </TableBody>
        </Table>
      </div>

      <motion.div
        initial={{ scale: 0.9 }}
        animate={{ scale: 1 }}
        transition={{ duration: 0.3 }}
        className="flex items-center justify-between p-6 bg-gradient-to-r from-blue-50 to-cyan-50 rounded-lg border-2 border-blue-200"
      >
        <div>
          <p className="text-sm text-muted-foreground mb-1">Total Score</p>
          <p className="text-3xl font-bold text-blue-700">
            {totalMarks}/{maxTotalMarks}
          </p>
        </div>
        <div className="text-right">
          <p className="text-sm text-muted-foreground mb-1">Overall Percentage</p>
          <p className="text-3xl font-bold text-cyan-700">{overallPercentage}%</p>
        </div>
      </motion.div>
    </motion.div>
  );
};
