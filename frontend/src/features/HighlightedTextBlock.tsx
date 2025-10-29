import { motion } from 'framer-motion';
import { HighlightSegment } from '@/types/supabase';

type HighlightedTextBlockProps = {
  text: string;
  highlights?: HighlightSegment[];
  showHighlights?: boolean;
};

export const HighlightedTextBlock = ({ text, highlights = [], showHighlights = true }: HighlightedTextBlockProps) => {
  if (!showHighlights || highlights.length === 0) {
    return (
      <p className="text-sm leading-relaxed text-foreground whitespace-pre-wrap break-words">
        {text}
      </p>
    );
  }

  return (
    <div className="text-sm leading-relaxed whitespace-pre-wrap break-words">
      {highlights.map((segment, index) => (
        <motion.span
          key={index}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: index * 0.02 }}
          className={
            segment.type === 'match'
              ? 'bg-green-200/60 text-green-900 px-0.5 rounded'
              : segment.type === 'mismatch'
              ? 'bg-red-200/60 text-red-900 px-0.5 rounded underline decoration-red-500'
              : 'text-muted-foreground'
          }
        >
          {segment.text}
        </motion.span>
      ))}
    </div>
  );
};
