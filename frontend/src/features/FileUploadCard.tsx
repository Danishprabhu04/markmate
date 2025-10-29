import { useCallback, useState } from 'react';
import { motion } from 'framer-motion';
import { Upload, FileText, CheckCircle2, XCircle } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { cn } from '@/lib/utils';

type FileUploadCardProps = {
  title: string;
  description: string;
  onFileSelect: (file: File) => void;
  uploadedFile?: {
    name: string;
    size: number;
    progress: number;
    status: 'pending' | 'uploading' | 'completed' | 'error';
  } | null;
};

export const FileUploadCard = ({ title, description, onFileSelect, uploadedFile }: FileUploadCardProps) => {
  const [isDragging, setIsDragging] = useState(false);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragging(false);

      const file = e.dataTransfer.files[0];
      if (file && file.type === 'application/pdf') {
        onFileSelect(file);
      }
    },
    [onFileSelect]
  );

  const handleFileInput = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) {
        onFileSelect(file);
      }
    },
    [onFileSelect]
  );

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
    >
      <Card
        className={cn(
          'border-2 border-dashed transition-all duration-300',
          isDragging && 'border-blue-500 bg-blue-50/50',
          uploadedFile?.status === 'completed' && 'border-green-500 bg-green-50/20'
        )}
      >
        <CardContent className="p-6">
          <div className="space-y-4">
            <div>
              <h3 className="text-lg font-semibold">{title}</h3>
              <p className="text-sm text-muted-foreground">{description}</p>
            </div>

            {!uploadedFile && (
              <div
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                className={cn(
                  'flex flex-col items-center justify-center py-12 px-4 rounded-lg border-2 border-dashed transition-colors cursor-pointer hover:bg-accent/50',
                  isDragging && 'border-blue-500 bg-blue-50/50'
                )}
                onClick={() => document.getElementById(`file-input-${title}`)?.click()}
              >
                <motion.div
                  animate={isDragging ? { scale: 1.1 } : { scale: 1 }}
                  transition={{ duration: 0.2 }}
                >
                  <Upload className="h-12 w-12 text-muted-foreground mb-4" />
                </motion.div>
                <p className="text-sm font-medium mb-1">Drop your PDF here or click to browse</p>
                <p className="text-xs text-muted-foreground">PDF files only, max 10MB</p>
                <input
                  id={`file-input-${title}`}
                  type="file"
                  accept=".pdf"
                  className="hidden"
                  onChange={handleFileInput}
                />
              </div>
            )}

            {uploadedFile && (
              <motion.div
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.3 }}
                className="space-y-3"
              >
                <div className="flex items-start justify-between p-4 bg-accent/50 rounded-lg">
                  <div className="flex items-start space-x-3 flex-1">
                    <FileText className="h-10 w-10 text-blue-600 flex-shrink-0" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium truncate">{uploadedFile.name}</p>
                      <p className="text-xs text-muted-foreground">{formatFileSize(uploadedFile.size)}</p>
                    </div>
                  </div>
                  <div>
                    {uploadedFile.status === 'completed' && (
                      <motion.div
                        initial={{ scale: 0 }}
                        animate={{ scale: 1 }}
                        transition={{ type: 'spring', stiffness: 200 }}
                      >
                        <CheckCircle2 className="h-6 w-6 text-green-600" />
                      </motion.div>
                    )}
                    {uploadedFile.status === 'error' && <XCircle className="h-6 w-6 text-red-600" />}
                  </div>
                </div>

                {uploadedFile.status === 'uploading' && (
                  <div className="space-y-2">
                    <div className="flex justify-between text-xs text-muted-foreground">
                      <span>Uploading...</span>
                      <span>{uploadedFile.progress}%</span>
                    </div>
                    <Progress value={uploadedFile.progress} className="h-2" />
                  </div>
                )}
              </motion.div>
            )}
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
};
