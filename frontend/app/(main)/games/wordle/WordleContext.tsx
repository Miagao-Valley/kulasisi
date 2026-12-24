'use client';

import React, {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  useRef,
} from 'react';
import { useAuth } from '@/components/providers/AuthProvider';
import { toast } from 'sonner';
import { LetterStatus, WordleGameStatus } from '@/types/games';
import { getWordleGame, submitWordleGuess } from '@/lib/games/wordle';

export const DEFAULT_LANG = 'eng';
export const DEFAULT_WORD_LENGTH = 5;
export const DEFAULT_MAX_GUESSES = 6;

const fallbackSolutions = [
  'HELLO',
  'WORLD',
  'CRANE',
  'EAGLE',
  'GOOSE',
  'ROBIN',
  'RAVEN',
];

export type GuessStatus = LetterStatus | 'empty';

/**
 * Checks a guess in games without an account, which are not on the server.
 */
function getLetterStatuses(guess: string, solution: string): LetterStatus[] {
  return guess.split('').map((letter, i) => {
    if (letter === solution[i]) return 'correct';
    return solution.includes(letter) ? 'present' : 'absent';
  });
}

interface WordleContextType {
  lang: string;
  wordLength: number;
  maxGuesses: number;
  solution: string;
  guesses: string[];
  guessStatuses: LetterStatus[][];
  currentGuessIdx: number;
  isLastGuessValid: boolean;
  addLetter: (letter: string) => void;
  removeLetter: () => void;
  submitGuess: () => void;
  gameStatus: WordleGameStatus;
  resetGame: () => void;
  loading: boolean;
  setLoading: (loading: boolean) => void;
  error: any;
  setError: (error: any) => void;
}

const WordleContext = createContext<WordleContextType | undefined>(undefined);

export const WordleProvider = ({
  lang: langParam = DEFAULT_LANG,
  wordLength: wordLengthProp = DEFAULT_WORD_LENGTH,
  children,
}: {
  lang?: string;
  wordLength?: number;
  children: React.ReactNode;
}) => {
  const auth = useAuth();

  const maxGuesses = DEFAULT_MAX_GUESSES;
  // Games without an account always use the defaults
  const lang = auth.isAuthenticated ? langParam : DEFAULT_LANG;
  const wordLength = auth.isAuthenticated
    ? wordLengthProp
    : DEFAULT_WORD_LENGTH;

  const [solution, setSolution] = useState('');
  const [guesses, setGuesses] = useState<string[]>(Array(maxGuesses).fill(''));
  const [guessStatuses, setGuessStatuses] = useState<LetterStatus[][]>([]);
  const [currentGuessIdx, setCurrentGuessIdx] = useState<number>(0);
  const [isLastGuessValid, setIsLastGuessValid] = useState(false);
  const [gameStatus, setGameStatus] = useState<WordleGameStatus>(
    WordleGameStatus.Playing
  );
  const [fetching, setLoading] = useState(false);
  const loading = fetching || auth.isLoading;
  const [error, setError] = useState<any>(null);

  // Cache to store invalid words
  const invalidWordsCache = useRef<Set<string>>(new Set());

  // Counts fetches, so that only the latest one is used
  const latestFetch = useRef(0);

  const fetchGameState = useCallback(async () => {
    const fetchId = ++latestFetch.current;

    // Use fallback solution if user is not authenticated
    if (!auth.isAuthenticated) {
      const fallbackSolution =
        fallbackSolutions[Math.floor(Math.random() * fallbackSolutions.length)];
      setSolution(fallbackSolution.toUpperCase());
      setLoading(false);
      return;
    }

    setLoading(true);
    const { data: fetchedGameState, error: err } = await getWordleGame(
      lang,
      wordLength
    );
    if (fetchId !== latestFetch.current) return;
    if (err) {
      setError(err);
      setLoading(false);
      return;
    }
    if (!fetchedGameState) {
      setLoading(false);
      return;
    }

    setSolution(fetchedGameState.solution ?? '');
    setGuessStatuses(fetchedGameState.guess_statuses ?? []);

    const guesses = fetchedGameState.guesses;
    const emptyGuesses = Array(maxGuesses - guesses.length).fill('');
    setGuesses(guesses.concat(emptyGuesses));
    setCurrentGuessIdx(guesses.length);

    setGameStatus(fetchedGameState.game_status);
    setLoading(false);
  }, [lang, wordLength, maxGuesses, auth.isAuthenticated]);

  const resetGame = useCallback(() => {
    setSolution('');
    setGuesses(Array(maxGuesses).fill(''));
    setGuessStatuses([]);
    setCurrentGuessIdx(0);
    setGameStatus(WordleGameStatus.Playing);
    setError(null);

    fetchGameState();

    invalidWordsCache.current.clear();
  }, [maxGuesses, fetchGameState]);

  const addLetter = useCallback(
    (letter: string) => {
      if (loading || gameStatus !== WordleGameStatus.Playing) return;
      if (guesses[currentGuessIdx]?.length >= wordLength) return;
      if (letter.length !== 1) return;

      setGuesses((prev) => {
        const newGuesses = [...prev];
        newGuesses[currentGuessIdx] =
          (newGuesses[currentGuessIdx] || '') + letter;
        return newGuesses;
      });
    },
    [guesses, currentGuessIdx, wordLength, gameStatus, loading]
  );

  const removeLetter = useCallback(() => {
    if (loading || gameStatus !== WordleGameStatus.Playing) return;
    if (guesses[currentGuessIdx]?.length === 0) return;
    setGuesses((prev) => {
      const newGuesses = [...prev];
      newGuesses[currentGuessIdx] =
        newGuesses[currentGuessIdx]?.slice(0, -1) || '';
      return newGuesses;
    });
  }, [guesses, currentGuessIdx, gameStatus, loading]);

  const submitGuess = useCallback(async () => {
    if (loading || gameStatus !== WordleGameStatus.Playing) return;

    const currentGuess = guesses[currentGuessIdx];

    if (currentGuess?.length !== wordLength) {
      toast.error(
        guesses[currentGuessIdx]?.length === 0
          ? 'Enter a word first!'
          : 'This word is too short!'
      );
      setIsLastGuessValid(false);
      return;
    }

    if (guesses.slice(0, currentGuessIdx).includes(currentGuess)) {
      toast.error('You have already guessed this word!');
      setIsLastGuessValid(false);
      return;
    }

    if (invalidWordsCache.current.has(currentGuess)) {
      toast.error('This word is not in the dictionary!');
      setIsLastGuessValid(false);
      return;
    }

    setIsLastGuessValid(true);

    // Validate guess manually if user is not authenticated
    if (!auth.isAuthenticated) {
      setGuesses((prevGuesses) => {
        const newGuesses = [...prevGuesses];
        newGuesses[currentGuessIdx] = currentGuess;
        return newGuesses;
      });
      setGuessStatuses((prev) => [
        ...prev,
        getLetterStatuses(currentGuess, solution),
      ]);
      setCurrentGuessIdx((prevIdx) => prevIdx + 1);

      if (currentGuess.toUpperCase() === solution.toUpperCase()) {
        setGameStatus(WordleGameStatus.Win);
      } else if (currentGuessIdx + 1 >= maxGuesses) {
        setGameStatus(WordleGameStatus.Lose);
      }

      return;
    }

    const { data, error } = await submitWordleGuess(
      lang,
      wordLength,
      currentGuess
    );

    if (error) {
      setIsLastGuessValid(false);
      toast.error(error.message);
      invalidWordsCache.current.add(currentGuess);
    } else if (data) {
      setIsLastGuessValid(true);

      const { game_status, guesses: updatedGuesses } = data.game;

      setSolution(data.game.solution ?? '');
      setGuessStatuses(data.game.guess_statuses ?? []);

      const emptyGuesses = Array(maxGuesses - updatedGuesses.length).fill('');
      setGuesses(updatedGuesses.concat(emptyGuesses));
      setCurrentGuessIdx(updatedGuesses.length);

      setGameStatus(game_status);
    }
  }, [
    solution,
    guesses,
    currentGuessIdx,
    lang,
    wordLength,
    maxGuesses,
    gameStatus,
    loading,
    auth.isAuthenticated,
  ]);

  // Get the game once it's known who is playing, and when the settings change
  useEffect(() => {
    if (!auth.isLoading) {
      resetGame();
    }
  }, [auth.isLoading, resetGame]);

  // Handle key presses
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) {
        return;
      }
      setIsLastGuessValid(true);
      const key = event.key.toUpperCase();
      if (/^[A-Z]$/.test(key)) {
        addLetter(key);
      } else if (key === 'BACKSPACE') {
        removeLetter();
      } else if (key === 'ENTER') {
        submitGuess();
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [addLetter, removeLetter, submitGuess]);

  return (
    <WordleContext.Provider
      value={{
        lang,
        wordLength,
        maxGuesses,
        solution,
        guesses,
        guessStatuses,
        currentGuessIdx,
        isLastGuessValid,
        addLetter,
        removeLetter,
        submitGuess,
        gameStatus,
        resetGame,
        loading,
        setLoading,
        error,
        setError,
      }}
    >
      {children}
    </WordleContext.Provider>
  );
};

export const useWordleContext = () => {
  const context = useContext(WordleContext);
  if (!context) {
    throw new Error('useWordleContext must be used within a WordleProvider');
  }
  return context;
};
