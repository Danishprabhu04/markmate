import React from 'react';
import { motion } from 'framer-motion';
import { Upload, FileSearch, RotateCw, ArrowRight, CheckCircle, Terminal } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Separator } from '@/components/ui/separator';
import { useToast } from '@/hooks/use-toast';
import { useEvaluationStore } from '@/store/evaluationStore';
import { FileUploadCard } from '@/features/FileUploadCard';
import { useNavigate } from 'react-router-dom';
import { Question, HighlightSegment, StudentAnswer, ResultsResponse } from '@/types/supabase';
import { apiService } from '@/services/api';

export const UploadPage: React.FC = () => {
  const { toast } = useToast();
  const navigate = useNavigate();
  const [isExtracting, setIsExtracting] = React.useState(false);

  const {
    studentScript,
    answerKey,
    setStudentScript,
    setAnswerKey,
    setQuestions,
    setCurrentSession,
    setAnswerKeyId,
    setScriptId,
    setProcessingStatus,
    processingStatus,
  } = useEvaluationStore();

  const handleFileSelect = async (type: 'student' | 'key', file: File) => {
    const uploadedFile = {
      file,
      name: file.name,
      size: file.size,
      progress: 0,
      status: 'uploading' as const,
    };

    if (type === 'student') {
      setStudentScript(uploadedFile);
    } else {
      setAnswerKey(uploadedFile);
    }

    for (let i = 0; i <= 100; i += 10) {
      await new Promise((resolve) => setTimeout(resolve, 100));
      if (type === 'student') {
        setStudentScript({ ...uploadedFile, progress: i });
      } else {
        setAnswerKey({ ...uploadedFile, progress: i });
      }
    }

    if (type === 'student') {
      setStudentScript({ ...uploadedFile, progress: 100, status: 'completed' });
    } else {
      setAnswerKey({ ...uploadedFile, progress: 100, status: 'completed' });
    }

    toast({
      title: 'File uploaded successfully',
      description: `${file.name} has been uploaded.`,
    });
  };

  const handleExtractContent = async () => {
    if (!studentScript || !answerKey) {
      toast({
        title: 'Missing files',
        description: 'Please upload both student script and answer key.',
        variant: 'destructive',
      });
      return;
    }

    setIsExtracting(true);
    setProcessingStatus('uploading_key');

    try {
      // Login with demo credentials (in production, handle auth properly)
      try {
        await apiService.login({ username: 'demo@example.com', password: 'demo123' });
      } catch (loginError) {
        // Try registering first
        try {
          await apiService.register({
            username: 'demo@example.com',
            email: 'demo@example.com',
            password: 'demo123',
            role: 'teacher'
          });
        } catch (registerError) {
          console.warn('Auth failed, proceeding without token', registerError);
        }
      }

      // Upload answer key
      const answerKeyResponse = await apiService.uploadAnswerKey(answerKey.file, 'Demo Answer Key', 'Demo Subject');
      setAnswerKeyId(answerKeyResponse.answer_key_id);
      setProcessingStatus('uploading_script');

      // Upload student script using the answer key ID
      const scriptResponse = await apiService.uploadAnswerScript(
        studentScript.file,
        answerKeyResponse.answer_key_id,
        'demo-student-001',
        'Demo Student'
      );
      setScriptId(scriptResponse.script_id);
      setProcessingStatus('processing');

      // Process the script
      await apiService.processAnswerScript(scriptResponse.script_id);

      // Wait a bit and try to get results
      let results: ResultsResponse | null = null;
      let attempts = 0;
      const maxAttempts = 30; // Wait up to 30 seconds

      while (!results && attempts < maxAttempts) {
        try {
          results = await apiService.getAnswerScriptResults(scriptResponse.script_id);
          if (results && results.status === 'completed') {
            break;
          }
          results = null; // Reset if not completed
        } catch (e) {
          // Not ready yet
        }
        if (!results) {
          await new Promise(resolve => setTimeout(resolve, 1000));
          attempts++;
        }
      }

      if (!results) {
        throw new Error('Processing timed out');
      }

      // Map results to frontend Question format
      const extractedQuestions: Question[] = results.results.map((answer, index) => {
        const keyQuestion = results!.answer_key.questions.find(q => q.question_number === answer.question_number);

        // Create simple highlights for the frontend
        const highlights: HighlightSegment[] = [
          {
            text: answer.student_answer,
            type: 'mismatch', // Simplified, could be enhanced
            start: 0,
            end: answer.student_answer.length,
          }
        ];

        return {
          id: `q-${answer.question_number}`,
          session_id: scriptResponse.script_id,
          question_number: answer.question_number,
          student_answer: answer.student_answer,
          answer_key: keyQuestion?.answer || '',
          marks_awarded: answer.final_score,
          max_marks: keyQuestion?.max_marks || 0,
          match_percentage: answer.ai_score * 10, // Adjust scale
          highlights,
          created_at: answer.created_at,
        };
      });

      setQuestions(extractedQuestions);

      const totalMarks = extractedQuestions.reduce((sum, q) => sum + q.marks_awarded, 0);
      const maxMarks = extractedQuestions.reduce((sum, q) => sum + q.max_marks, 0);
      const accuracyScore = extractedQuestions.reduce((sum, q) => sum + q.match_percentage, 0) / extractedQuestions.length;

      setCurrentSession({
        id: scriptResponse.script_id,
        user_id: 'demo-user-id',
        student_script_name: studentScript.name,
        answer_key_name: answerKey.name,
        total_questions: extractedQuestions.length,
        total_marks: totalMarks,
        max_marks: maxMarks,
        accuracy_score: accuracyScore,
        status: 'completed',
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      });

      setProcessingStatus('completed');

      toast({
        title: 'AI Evaluation Complete',
        description: `Successfully evaluated ${extractedQuestions.length} questions.`,
      });

      // Navigate to results page
      navigate('/results');
    } catch (error) {
      console.error('Processing error:', error);
      setProcessingStatus('error');
      toast({
        title: 'Processing failed',
        description: error instanceof Error ? error.message : 'An error occurred during AI processing.',
        variant: 'destructive',
      });
    } finally {
      setIsExtracting(false);
    }
  };

  const canExtract = studentScript?.status === 'completed' && answerKey?.status === 'completed';

  return (
    <div className="max-w-7xl mx-auto px-6 py-8 space-y-12">
      <div className="text-center space-y-2">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          <h1 className="text-4xl font-bold font-mono bg-gradient-to-r from-foreground via-foreground to-foreground/70 bg-clip-text text-transparent">
            UPLOAD FILES
          </h1>
          <p className="text-lg text-muted-foreground font-mono">
            Drop your PDFs. Let's grade.
          </p>
        </motion.div>
      </div>

      {/* Terminal Style Upload Area - tighter */}
      <div className="bg-card border-2 border-primary/20 rounded overflow-hidden">
        <div className="bg-primary/5 px-3 py-2 border-b border-primary/20">
          <div className="text-xs text-muted-foreground font-mono">markmate ~ upload</div>
        </div>

        <div className="p-4 space-y-4">
          {/* File Status Display */}
          <div className="bg-black/90 text-green-400 p-4 rounded font-mono text-sm space-y-2">
            <div className="flex items-center space-x-2">
              <Terminal className="h-4 w-4" />
              <span>Files in workspace:</span>
            </div>

            <div className="pl-4 space-y-1">
              {studentScript && (
                <div className={`flex items-center space-x-2 ${studentScript.status === 'completed' ? 'text-green-400' : 'text-yellow-400'}`}>
                  <span>{studentScript.status === 'completed' ? '✓' : '⟳'}</span>
                  <span>student.pdf</span>
                  <span className="text-muted-foreground">({studentScript.progress || 0}%)</span>
                </div>
              )}

              {answerKey && (
                <div className={`flex items-center space-x-2 ${answerKey.status === 'completed' ? 'text-green-400' : 'text-yellow-400'}`}>
                  <span>{answerKey.status === 'completed' ? '✓' : '⟳'}</span>
                  <span>answer-key.pdf</span>
                  <span className="text-muted-foreground">({answerKey.progress || 0}%)</span>
                </div>
              )}

              {!studentScript && !answerKey && (
                <div className="text-muted-foreground italic">No files uploaded yet</div>
              )}
            </div>

            {(studentScript?.status === 'completed' && answerKey?.status === 'completed') && (
              <div className="border-t border-green-400/30 pt-2 mt-4">
                <div className="text-green-400">Both files ready for processing</div>
              </div>
            )}
          </div>

          {/* Upload Cards */}
          <div className="grid md:grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="w-full">
              <FileUploadCard
                title="Student Script"
                description="Upload the student's answer paper"
                onFileSelect={(file) => handleFileSelect('student', file)}
                uploadedFile={studentScript}
              />
            </div>

            <div className="w-full">
              <FileUploadCard
                title="Answer Key"
                description="Upload the official answer key"
                onFileSelect={(file) => handleFileSelect('key', file)}
                uploadedFile={answerKey}
              />
            </div>
          </div>

          {/* Process Button */}
          <div className="text-center pt-4">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.3 }}
            >
              <Button
                size="lg"
                onClick={handleExtractContent}
                disabled={!canExtract || isExtracting}
                className={`font-mono px-8 py-4 text-lg ${
                  canExtract && !isExtracting
                    ? 'bg-gradient-to-r from-primary to-purple-600 hover:from-primary/90 hover:to-purple-600/90'
                    : ''
                }`}
              >
              {isExtracting ? (
                <div className="flex items-center space-x-3">
                  <RotateCw className="h-6 w-6 animate-spin flex-shrink-0" />
                  <div className="text-center flex-1">
                    <div>PROCESSING FILES...</div>
                    <div className="text-sm opacity-75">This may take a moment</div>
                  </div>
                </div>
              ) : (
                <div className="flex items-center space-x-3">
                  <FileSearch className="h-6 w-6 flex-shrink-0" />
                  <div className="text-center flex-1">
                    <div>EXTRACT & ANALYZE</div>
                    <div className="text-sm opacity-75">Compare student answers vs key</div>
                  </div>
                </div>
              )}
            </Button>

            {canExtract && !isExtracting && (
              <p className="text-l text-muted-foreground font-mono mt-6 ">
                Ready to extract questions and perform analysis
              </p>
            )}
            </motion.div>
          </div>
        </div>
      </div>

      {/* Instructions */}
      <div className="bg-muted/50 rounded-lg p-6 border border-primary/10">
        <div className="space-y-3">
          <h3 className="font-bold font-mono text-lg">INSTRUCTIONS</h3>
          <div className="space-y-2 font-mono text-sm text-muted-foreground">
            <div>1. Upload both student answer script and answer key PDFs</div>
            <div>2. Wait for upload confirmation (green checkmarks)</div>
            <div>3. Click "Extract & Analyze" to process the files</div>
            <div>4. AI will automatically extract and compare content</div>
          </div>
        </div>
      </div>
    </div>
  );
};
