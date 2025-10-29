import { HighlightSegment } from '@/lib/supabase';

export const mockExtractPDF = async (file: File): Promise<{ questionNumber: number; text: string; maxMarks: number }[]> => {
  await new Promise((resolve) => setTimeout(resolve, 2000));

  const isAnswerKey = file.name.toLowerCase().includes('key') || file.name.toLowerCase().includes('answer');

  if (isAnswerKey) {
    return [
      {
        questionNumber: 1,
        text: 'Photosynthesis is the process by which green plants use sunlight, water, and carbon dioxide to produce glucose and oxygen. The process occurs in chloroplasts and involves light-dependent and light-independent reactions.',
        maxMarks: 5,
      },
      {
        questionNumber: 2,
        text: 'The Pythagorean theorem states that in a right-angled triangle, the square of the hypotenuse is equal to the sum of squares of the other two sides. Formula: a² + b² = c²',
        maxMarks: 3,
      },
      {
        questionNumber: 3,
        text: 'World War II began in 1939 and ended in 1945. Major causes included the Treaty of Versailles, rise of fascism, failure of the League of Nations, and expansionist policies of Germany, Italy, and Japan.',
        maxMarks: 4,
      },
      {
        questionNumber: 4,
        text: 'Newton\'s three laws of motion are: 1) An object at rest stays at rest unless acted upon by force, 2) Force equals mass times acceleration (F=ma), 3) For every action there is an equal and opposite reaction.',
        maxMarks: 6,
      },
      {
        questionNumber: 5,
        text: 'The water cycle includes evaporation, condensation, precipitation, and collection. Water evaporates from surfaces, forms clouds through condensation, falls as precipitation, and collects in bodies of water.',
        maxMarks: 4,
      },
    ];
  } else {
    return [
      {
        questionNumber: 1,
        text: 'Photosynthesis is a process where green plants make food using sunlight, water and carbon dioxide. It happens in chloroplasts and produces glucose and oxygen.',
        maxMarks: 5,
      },
      {
        questionNumber: 2,
        text: 'The Pythagorean theorem is about right triangles. The hypotenuse squared equals the sum of the other two sides squared. The formula is a² + b² = c²',
        maxMarks: 3,
      },
      {
        questionNumber: 3,
        text: 'World War II started in 1939 and finished in 1945. It was caused by the Treaty of Versailles, fascism, and Germany\'s expansion.',
        maxMarks: 4,
      },
      {
        questionNumber: 4,
        text: 'Newton has three laws. First law says objects stay still unless forced. Second law is F=ma. Third law says every action has a reaction.',
        maxMarks: 6,
      },
      {
        questionNumber: 5,
        text: 'The water cycle has evaporation, condensation, and precipitation. Water goes up, makes clouds, and comes back down as rain.',
        maxMarks: 4,
      },
    ];
  }
};

export const compareTexts = (studentText: string, keyText: string): { matchPercentage: number; highlights: HighlightSegment[] } => {
  const studentWords = studentText.toLowerCase().split(/\s+/);
  const keyWords = keyText.toLowerCase().split(/\s+/);

  const keyWordSet = new Set(keyWords);
  let matchedWords = 0;

  studentWords.forEach((word) => {
    if (keyWordSet.has(word)) {
      matchedWords++;
    }
  });

  const matchPercentage = Math.round((matchedWords / keyWords.length) * 100);

  const highlights: HighlightSegment[] = [];
  let currentPosition = 0;

  const words = studentText.split(/(\s+)/);

  words.forEach((word) => {
    if (word.trim()) {
      const isMatch = keyWordSet.has(word.toLowerCase());
      highlights.push({
        text: word,
        type: isMatch ? 'match' : 'mismatch',
        start: currentPosition,
        end: currentPosition + word.length,
      });
    }
    currentPosition += word.length;
  });

  return { matchPercentage, highlights };
};

export const calculateSuggestedMarks = (matchPercentage: number, maxMarks: number): number => {
  if (matchPercentage >= 90) return maxMarks;
  if (matchPercentage >= 80) return Math.round(maxMarks * 0.9);
  if (matchPercentage >= 70) return Math.round(maxMarks * 0.8);
  if (matchPercentage >= 60) return Math.round(maxMarks * 0.7);
  if (matchPercentage >= 50) return Math.round(maxMarks * 0.6);
  if (matchPercentage >= 40) return Math.round(maxMarks * 0.5);
  return Math.round(maxMarks * 0.3);
};
