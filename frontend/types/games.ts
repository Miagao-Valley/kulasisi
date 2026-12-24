export enum WordleGameStatus {
  Playing = 'playing',
  Win = 'win',
  Lose = 'lose',
}

/**
 * Represents the result of a letter in a guess.
 */
export type LetterStatus = 'correct' | 'present' | 'absent';

/**
 * Represents a Wordle game. The solution is null until the game is over.
 */
export interface WordleGame {
  id: number;
  player: string;
  lang: string;
  word_length: number;
  max_guesses: number;
  solution: string | null;
  guesses: string[];
  guess_statuses: LetterStatus[][];
  game_status: WordleGameStatus;
  date_start: string;
  date_end: string;
}

/**
 * Represents the statistics for a Wordle game.
 */
export interface WordleGameStats {
  total_games: number;
  games_won: number;
  games_lost: number;
  win_rate: number;
}
