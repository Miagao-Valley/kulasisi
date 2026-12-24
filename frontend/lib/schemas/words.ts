import { z } from 'zod';

export const addWordSchema = z.object({
  word: z
    .string()
    .min(1, 'Word is required')
    .max(64, 'Word must be 64 characters or fewer')
    // Same as word_validator in the backend
    .regex(
      /^[\p{L}\p{M}\p{N}_\-'’ʼ ]+$/u,
      'Word can only contain letters, numbers, dashes, underscores, apostrophes, and spaces'
    ),
  lang: z.string().min(1, 'Language is required'),
  source_title: z.string().optional(),
  source_link: z.string().url().optional().or(z.literal('')),
});

export type AddWordSchema = z.infer<typeof addWordSchema>;

export const updateWordSchema = z.object({
  source_title: z.string().optional(),
  source_link: z.string().url().optional().or(z.literal('')),
});

export type UpdateWordSchema = z.infer<typeof updateWordSchema>;
