import { motion } from 'framer-motion';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Question } from '@/types/supabase';
import { HighlightedTextBlock } from './HighlightedTextBlock';

type ExtractedQuestionViewProps = {
  question: Question;
  showComparison?: boolean;
};

export const ExtractedQuestionView = ({ question, showComparison = true }: ExtractedQuestionViewProps) => {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
    >
      <Card className="hover:shadow-lg border-0 shadow-sm bg-gradient-to-br from-white to-gray-50/30 dark:from-gray-900 dark:to-gray-800/50">
        <CardHeader className="pb-4 bg-gradient-to-r from-primary/5 to-secondary/5 border-b border-border/50">
          <div className="flex items-center justify-between">
            <div className="space-y-1">
              <CardTitle className="text-xl font-bold text-foreground">
                Question {question.question_number}
              </CardTitle>
              <p className="text-sm text-muted-foreground">Analysis and comparison results</p>
            </div>
            <div className="flex flex-col items-end space-y-2">
              <Badge
                variant={question.match_percentage >= 80 ? 'default' : question.match_percentage >= 60 ? 'secondary' : 'destructive'}
                className="text-sm px-3 py-1 font-medium"
              >
                {question.match_percentage.toFixed(1)}% Match
              </Badge>
              <Badge variant="outline" className="text-xs">
                {question.marks_awarded}/{question.max_marks} marks
              </Badge>
            </div>
          </div>
        </CardHeader>

        <CardContent className="space-y-6 p-6">
          {showComparison ? (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="space-y-3">
                <div className="flex items-center space-x-2 pb-2 border-b border-border">
                  <div className="w-3 h-3 bg-orange-500 rounded-full shadow-sm"></div>
                  <h4 className="font-semibold text-sm text-muted-foreground uppercase tracking-wide">
                    Student Answer
                  </h4>
                </div>
                <div className="bg-gradient-to-br from-orange-50/50 to-orange-100/30 dark:from-orange-950/30 dark:to-orange-900/20 rounded-lg border border-orange-200/50 dark:border-orange-800/30 p-4">
                  <ScrollArea className="h-48 w-full">
                    <div className="pr-4">
                      <p className="text-sm leading-relaxed text-foreground whitespace-pre-wrap">
                        {question.student_answer}
                      </p>
                    </div>
                  </ScrollArea>
                </div>
              </div>

              <div className="space-y-3">
                <div className="flex items-center space-x-2 pb-2 border-b border-border">
                  <div className="w-3 h-3 bg-blue-500 rounded-full shadow-sm"></div>
                  <h4 className="font-semibold text-sm text-muted-foreground uppercase tracking-wide">
                    Expected Answer
                  </h4>
                </div>
                <div className="bg-gradient-to-br from-blue-50/50 to-blue-100/30 dark:from-blue-950/30 dark:to-blue-900/20 rounded-lg border border-blue-200/50 dark:border-blue-800/30 p-4">
                  <ScrollArea className="h-48 w-full">
                    <div className="pr-4">
                      <p className="text-sm leading-relaxed text-foreground whitespace-pre-wrap">
                        {question.answer_key}
                      </p>
                    </div>
                  </ScrollArea>
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-6">
              <div className="space-y-3">
                <div className="flex items-center space-x-2 pb-2 border-b border-border">
                  <div className="w-3 h-3 bg-orange-500 rounded-full shadow-sm"></div>
                  <h4 className="font-semibold text-sm text-muted-foreground uppercase tracking-wide">
                    Student Answer
                  </h4>
                </div>
                <div className="bg-gradient-to-br from-orange-50/50 to-orange-100/30 dark:from-orange-950/30 dark:to-orange-900/20 rounded-lg border border-orange-200/50 dark:border-orange-800/30 p-4">
                  <ScrollArea className="h-48 w-full">
                    <div className="pr-4">
                      <p className="text-sm leading-relaxed text-foreground whitespace-pre-wrap">
                        {question.student_answer}
                      </p>
                    </div>
                  </ScrollArea>
                </div>
              </div>

              <Separator />

              <div className="space-y-3">
                <div className="flex items-center space-x-2 pb-2 border-b border-border">
                  <div className="w-3 h-3 bg-blue-500 rounded-full shadow-sm"></div>
                  <h4 className="font-semibold text-sm text-muted-foreground uppercase tracking-wide">
                    Expected Answer
                  </h4>
                </div>
                <div className="bg-gradient-to-br from-blue-50/50 to-blue-100/30 dark:from-blue-950/30 dark:to-blue-900/20 rounded-lg border border-blue-200/50 dark:border-blue-800/30 p-4">
                  <ScrollArea className="h-48 w-full">
                    <div className="pr-4">
                      <p className="text-sm leading-relaxed text-foreground whitespace-pre-wrap">
                        {question.answer_key}
                      </p>
                    </div>
                  </ScrollArea>
                </div>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
};
