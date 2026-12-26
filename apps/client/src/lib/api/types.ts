/** The shapes agreed in docs/api-contract.md. Use the generated ones once they exist */

export type BookMatch = {
  title: string;
  author: string;
  cover_url: string | null;
  catalogue_id: string | null;
};

export type Book = BookMatch & {
  id: string;
  last_chapter: string | null;
  last_read_at: string | null;
  entry_count: number;
};

export type Mood =
  'tense' | 'sad' | 'happy' | 'romantic' | 'funny' | 'calm' | 'curious' | 'neutral';

export type Entry = {
  id: string;
  book_id: string;
  chapter: string;
  language: string | null;
  mood: Mood;
  transcript: string;
  transcript_shown: string;
  takeaways: string[];
  recap_available: boolean;
  created_at: string;
};

export type Recap = {
  id: string;
  book_id: string;
  scope: 'recent' | 'whole_book';
  language: string | null;
  text_shown: string;
  /** Null until the backend can speak */
  audio_url: string | null;
  seconds: number;
};
