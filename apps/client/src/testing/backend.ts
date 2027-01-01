/**
 * A small backend in memory, for tests. Import it before anything else: the client keeps the
 * fetch it finds when it loads. It follows docs/api-contract.md and the backend plan.
 */
import type { Blurt } from '@/lib/api/blurts';
import type { Settings } from '@/lib/api/settings';
import type { Book, BookMatch, Entry, Recap } from '@/lib/api/types';
import type { NewPin, Profile, SavedPin } from '@/lib/api/you';

type Saved = {
  owner: string;
  book: Book;
  /** They said how many pages their copy has */
  ownPages?: boolean;
  entries: Entry[];
  recaps: Recap[];
};

let books: Saved[] = [];
let readers: string[] = [];
let made = 0;
let failures: { path: RegExp; code: string }[] = [];
type Held = { path: RegExp; until: Promise<void> };
let held: Held[] = [];
let stopped: Held[] = [];
/** Each call that arrived, such as "POST /v1/books" */
export const calls: string[] = [];
/** Null while this backend has no login, like the live one. Else the journal of each email */
let logins: Record<string, string> | null = null;
/** After a login, a token can open the journal of another one */
let opens: Record<string, string> = {};
/** The code in every email */
export const CODE = '123456';
/** Who got an email */
export const emailed: string[] = [];
/** What people said about Blurt */
export const feedback: unknown[] = [];
/** What people searched for */
export const searched: string[] = [];
/** What every search finds */
export const catalogue: BookMatch[] = [
  { title: 'Godan', author: 'Premchand', cover_url: null, catalogue_id: '/works/OL1W' },
  { title: 'Nirmala', author: 'Premchand', cover_url: null, catalogue_id: '/works/OL2W' },
];
/** What Sarvam hears next. A sentence is a takeaway */
const HEARD = { text: 'He lied. I am sure.', takeaways: ['He lied.', 'I am sure.'] };
let heard = HEARD;
const AUTOMATIC: Settings = { language: null, script: null, voice: null };
let settings = AUTOMATIC;
/** Newest first. Null while the window is switched off, like on the live server */
/** Real friends, the names people gave, and who made each invite, by reader */
let friends: [string, string][] = [];
let names: Record<string, string> = {};
let invites: Record<string, string> = {};
let profiles: Record<string, Profile> = {};
let pinned: (SavedPin & { owner: string })[] = [];
let blurts: Blurt[] | null = null;
let gone: string[] = [];
/** What people posted or reported */
export const posted: unknown[] = [];
/** Entries that came with "this begins a new session", by `client_id` */
export const began: string[] = [];

export const backend = {
  reset: () => {
    heard = HEARD;
    logins = null;
    opens = {};
    emailed.length = 0;
    settings = AUTOMATIC;
    friends = [];
    names = {};
    invites = {};
    profiles = {};
    pinned = [];
    blurts = null;
    gone = [];
    posted.length = 0;
    began.length = 0;
    books = [];
    readers = [];
    failures = [];
    held = [];
    stopped = [];
    calls.length = 0;
    searched.length = 0;
    feedback.length = 0;
  },
  forgetReaders: () => {
    readers = [];
  },
  hear: (text: string, takeaways: string[]) => {
    heard = { text, takeaways };
  },
  /** The next call to this address fails. "offline" gives no answer at all */
  failNext: (path: RegExp, code: string) => void failures.push({ path, code }),
  /** The next call to this address does its work, and answers only after `letGo` */
  holdNext: (path: RegExp) => holdIn(held, path),
  /** The next call to this address starts its work only after `letGo` */
  stopNext: (path: RegExp) => holdIn(stopped, path),
  /** Switches login on. With books, somebody has a journal with them under this email */
  login: (email?: string, ...titles: string[]) => {
    logins ??= {};
    if (!email) return;
    const owner = someone('');
    logins[email] = owner;
    for (const title of titles) addBookOf(owner, { ...catalogue[0]!, title });
  },
  /** Switches the window on, with these in it. Call it again for what comes next */
  blurts: (...now: Blurt[]) => {
    gone = (blurts ?? [])
      .map(({ id }) => id)
      .filter((id) => !now.some((b) => b.id === id));
    blurts = now;
  },
  /** Somebody else has a link. Gives their code */
  someoneInvites: (name: string): string => inviteFrom(someone(name)),
  /** Somebody else opens this link and accepts */
  someoneAccepts: (code: string, name: string) =>
    void friends.push([invites[code]!, someone(name)]),
  /** What others see */
  names: () => Object.values(names),
  /** How many tokens still work */
  devices: () => readers.length,
  /** Newest first */
  pins: () => pinned,
  /** What they said about themselves on another device */
  profile: (email: string, own: Partial<Profile>) => {
    const owner = logins![email]!;
    profiles[owner] = { ...profileOf(owner), ...own };
  },
  profiles: () => Object.values(profiles),
  everything: () => books,
  entries: () => books.flatMap((saved) => saved.entries),
  settings: () => settings,
};

function someone(name: string): string {
  const owner = `token-${++made}`;
  readers.push(owner);
  names[owner] = name;
  return owner;
}

function addBookOf(owner: string, match: BookMatch): Saved {
  const book = { ...match, id: `book-${++made}` } as Book;
  const saved = { owner, book, entries: [], recaps: [] };
  books.unshift(saved);
  return saved;
}

const profileOf = (owner: string): Profile =>
  profiles[owner] ?? { name: '', line: '', card_colours: null, card_picture: 'books' };

async function answerPins(request: Request, method: string, path: string, owner: string) {
  if (method === 'GET')
    return json(
      200,
      pinned.filter((pin) => pin.owner === owner),
    );
  if (method === 'POST') {
    const pin = (await request.json()) as NewPin;
    const same = pinned.find((one) => one.client_id === pin.client_id);
    if (same) return json(200, same);
    const book = books.find((one) => one.owner === owner && one.book.id === pin.book_id);
    if (pin.book_id && !book) return refuse(404, 'not_found');
    const saved = {
      owner,
      id: `pin-${++made}`,
      client_id: pin.client_id,
      text: pin.text,
      book_id: pin.book_id ?? null,
      book_title: pin.book_title ?? null,
      book_author: pin.book_author ?? null,
      entry_id: pin.entry_id ?? null,
      created_at: new Date().toISOString(),
    };
    pinned.unshift(saved);
    return json(201, saved);
  }
  const pin = pinned.find(({ id }) => id === path.split('/').at(-1));
  if (pin?.owner !== owner) return refuse(404, 'not_found');
  if (method === 'PATCH') {
    Object.assign(pin, await request.json());
    return json(200, pin);
  }
  pinned = pinned.filter((one) => one !== pin);
  return json(204, null);
}

const shorten = (email: string) => email.replace(/^(..)[^@]*/, '$1…');

async function answerLogin(request: Request, call: string, owner: string, token: string) {
  if (!logins) return refuse(404, 'not_found');
  const mine = Object.keys(logins).find((email) => logins![email] === owner);
  if (call === 'GET /v1/me/login')
    return json(200, { email: mine ? shorten(mine) : null });
  if (call === 'DELETE /v1/me/login') {
    readers = readers.filter((reader) => reader !== token);
    return json(204, null);
  }
  if (call === 'DELETE /v1/me/login/others') {
    readers = readers.filter((one) => one === token || (opens[one] ?? one) !== owner);
    return json(204, null);
  }
  const { email, code, join } = (await request.json()) as {
    email: string;
    code: string;
    join?: boolean;
  };
  if (call === 'POST /v1/me/login/code') {
    emailed.push(email);
    return json(204, null);
  }
  if (code !== CODE) return refuse(422, 'code_wrong');
  const other = logins[email];
  const answer = {
    email: shorten(email),
    joined: false,
    moved_books: [] as object[],
    needs_yes: null as object | null,
  };
  if (!other || other === owner) {
    logins[email] = owner;
    return json(200, answer);
  }
  const here = books.filter((saved) => saved.owner === owner).length;
  const hasPins = pinned.some((pin) => pin.owner === owner);
  if (!join && (here > 0 || hasPins))
    return json(200, { ...answer, needs_yes: { books: here } });
  const theirs = books.filter((saved) => saved.owner === other);
  for (const saved of books.filter((one) => one.owner === owner)) {
    const same = theirs.find(({ book }) => book.title === saved.book.title);
    saved.owner = other;
    if (!same) continue;
    same.entries.push(...saved.entries.map((e) => ({ ...e, book_id: same.book.id })));
    books = books.filter((one) => one !== saved);
    answer.moved_books.push({ from: saved.book.id, to: same.book.id });
  }
  for (const pin of pinned) if (pin.owner === owner) pin.owner = other;
  opens[token] = other;
  return json(200, { ...answer, joined: true });
}

function inviteFrom(owner: string): string {
  const code = `code-${++made}`;
  invites[code] = owner;
  return code;
}

/** Everyone else reads Godan */
const friendsOf = (owner: string) =>
  friends
    .filter((pair) => pair.includes(owner))
    .map(([one, other]) => (one === owner ? other : one))
    .map((id) => ({
      id,
      name: names[id] ?? '',
      reading: [{ book: catalogue[0]!, last_read_at: new Date().toISOString() }],
    }));

async function answerFriends(request: Request, call: string, owner: string) {
  if (call === 'GET /v1/friends') return json(200, friendsOf(owner));
  if (call.startsWith('DELETE /v1/friends/')) {
    const id = call.split('/').at(-1)!;
    friends = friends.filter((pair) => !(pair.includes(owner) && pair.includes(id)));
    return json(204, null);
  }
  if (call === 'POST /v1/invites') {
    if (!names[owner]) return refuse(409, 'name_needed');
    return json(201, { code: inviteFrom(owner), expires_at: new Date().toISOString() });
  }
  const { code } = (await request.json()) as { code: string };
  const from = invites[code];
  if (!from) return refuse(404, 'not_found');
  if (call === 'POST /v1/invites/open') {
    const nothing = { circle_name: null, book: null, people: null };
    return json(200, { from_name: names[from], ...nothing });
  }
  if (from === owner) return refuse(422, 'invalid_input');
  if (!names[owner]) return refuse(409, 'name_needed');
  friends.push([from, owner]);
  return json(200, { friend_id: from, circle_id: null });
}

function holdIn(list: Held[], path: RegExp) {
  let letGo = () => {};
  const until = new Promise<void>((resolve) => {
    letGo = resolve;
  });
  list.push({ path, until });
  return () => letGo();
}

const take = <T extends { path: RegExp }>(from: T[], call: string): T | undefined => {
  const at = from.findIndex(({ path }) => path.test(call));
  return at < 0 ? undefined : from.splice(at, 1)[0];
};

const json = (status: number, body: unknown) =>
  new Response(status === 204 ? null : JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
const refuse = (status: number, code: string) =>
  json(status, { error: { code, message: code, retry: false } });

/** The newest entry that says how far they are. See "How far they are" in the contract */
function placeIn({ pages }: Book, entries: Entry[]) {
  const newest = entries.find(({ page, percent }) => (page ?? percent) != null);
  const page = newest?.page ?? null;
  const share = page && pages ? Math.round((page / pages) * 100) : null;
  const percent = newest?.percent ?? share;
  return { page, percent: percent && Math.min(100, Math.max(1, percent)) };
}

const withCounts = ({ book, entries }: Saved): Book => ({
  ...book,
  ...placeIn(book, entries),
  entry_count: entries.length,
  last_chapter: entries.find(({ chapter }) => chapter)?.chapter ?? null,
  last_read_at: entries[0]?.created_at ?? null,
});

async function answer(request: Request, call: string): Promise<Response> {
  const [method, path] = call.split(' ') as [string, string];
  if (call === 'POST /v1/readers') {
    const token = `token-${++made}`;
    readers.push(token);
    return json(201, { reader_id: token, token });
  }
  const token = request.headers.get('Authorization')?.replace('Bearer ', '') ?? '';
  if (!readers.includes(token)) return refuse(401, 'unauthorized');
  const owner = opens[token] ?? token;
  if (path.startsWith('/v1/me/login')) return answerLogin(request, call, owner, token);
  const own = books.filter((saved) => saved.owner === owner);
  if (call === 'DELETE /v1/me') {
    readers = readers.filter((reader) => reader !== owner);
    books = books.filter((saved) => saved.owner !== owner);
    return json(204, null);
  }
  if (call === 'POST /v1/feedback') {
    feedback.push(await request.json());
    return json(204, null);
  }
  if (path.startsWith('/v1/blurts')) return answerBlurts(request, method, path);
  if (call === 'GET /v1/books/popular') return json(200, catalogue);
  if (call === 'GET /v1/books/search') {
    searched.push(new URL(request.url).searchParams.get('q') ?? '');
    return json(200, catalogue);
  }

  if (/^\/v1\/(friends|invites)/.test(path)) return answerFriends(request, call, owner);
  if (call === 'PATCH /v1/me/profile') {
    profiles[owner] = { ...profileOf(owner), ...(await request.json()) };
    names[owner] = profiles[owner]!.name;
    return json(200, profiles[owner]);
  }
  if (call === 'GET /v1/me/profile') return json(200, profileOf(owner));
  if (path.startsWith('/v1/pins')) return answerPins(request, method, path, owner);
  if (path === '/v1/me') {
    if (method === 'PATCH') settings = { ...settings, ...(await request.json()) };
    return json(200, settings);
  }
  if (call === 'GET /v1/books') {
    const lastRead = ({ entries }: Saved) => entries[0]?.created_at ?? '';
    const sorted = [...own].sort((a, b) => lastRead(b).localeCompare(lastRead(a)));
    return json(200, sorted.map(withCounts));
  }
  if (call === 'POST /v1/books') {
    const match = (await request.json()) as Book;
    if (!match.title.trim()) return refuse(422, 'invalid_input');
    const same = own.find(
      ({ book }) => book.title === match.title && book.author === match.author,
    );
    if (same) return json(200, withCounts(same));
    return json(201, withCounts(addBookOf(owner, match)));
  }
  const changed = method === 'PATCH' && /^\/v1\/books\/([^/]+)$/.exec(path)?.[1];
  if (changed) {
    const saved = own.find(({ book }) => book.id === changed);
    if (!saved) return refuse(404, 'not_found');
    Object.assign(saved.book, await request.json());
    saved.ownPages = true;
    return json(200, withCounts(saved));
  }
  const inBook = /^\/v1\/books\/([^/]+)\/entries$/.exec(path)?.[1];
  if (inBook) {
    const saved = own.find(({ book }) => book.id === inBook);
    if (!saved) return refuse(404, 'not_found');
    if (method === 'GET') return json(200, saved.entries);
    // React Native's own types leave out how to read a form
    const form = (await request.formData()) as unknown as Map<string, unknown>;
    const client_id = String(form.get('client_id'));
    const same = saved.entries.find((entry) => entry.client_id === client_id);
    if (same) return json(200, same);
    // Typed words stay as they are, but a form sends each line break as two letters
    const typed = form.get('text');
    if (typed != null && form.get('audio') != null) return refuse(422, 'invalid_input');
    const words = typed == null ? heard.text : String(typed).replaceAll('\r\n', '\n');
    const entry: Entry = {
      id: `entry-${++made}`,
      book_id: inBook,
      client_id,
      chapter: String(form.get('chapter')),
      language: 'en-IN',
      mood: 'neutral',
      transcript: words,
      transcript_shown: words,
      typed: typed != null,
      takeaways: heard.takeaways,
      created_at: new Date().toISOString(),
      recap_available: true,
    };
    saved.entries.unshift(entry);
    if (form.get('new_session') === 'true') began.push(client_id);
    return json(201, entry);
  }
  const recapOf = /^\/v1\/books\/([^/]+)\/recaps$/.exec(path)?.[1];
  if (recapOf) {
    const saved = own.find(({ book }) => book.id === recapOf);
    const newest = saved?.entries[0];
    if (!saved) return refuse(404, 'not_found');
    if (!newest) return refuse(422, 'nothing_to_recap');
    const { scope } = (await request.json()) as Pick<Recap, 'scope'>;
    const text_shown = `${scope}: ${newest.takeaways.join(' ')}`;
    const same = saved.recaps.find((recap) => recap.text_shown === text_shown);
    if (same) return json(200, same);
    const id = `recap-${++made}`;
    const recap: Recap = {
      id,
      book_id: recapOf,
      scope,
      language: 'en-IN',
      text_shown,
      seconds: 8,
      audio_url: `/v1/recaps/${id}/audio`,
    };
    saved.recaps.push(recap);
    return json(201, recap);
  }
  const heardOf = /^\/v1\/recaps\/([^/]+)\/audio$/.exec(path)?.[1];
  if (heardOf) {
    const found = own.some(({ recaps }) => recaps.some(({ id }) => id === heardOf));
    return found ? new Response('sound') : refuse(404, 'not_found');
  }
  const id = /^\/v1\/entries\/([^/]+)$/.exec(path)?.[1];
  const home = own.find(({ entries }) => entries.some((entry) => entry.id === id));
  if (!home) return refuse(404, 'not_found');
  // Like the real one: a recap must not tell what they corrected or deleted
  home.recaps = [];
  if (method === 'DELETE') {
    home.entries = home.entries.filter((entry) => entry.id !== id);
    return json(204, null);
  }
  const entry = home.entries.find((item) => item.id === id)!;
  const change = (await request.json()) as Partial<Entry>;
  if (change.page) {
    Object.assign(entry, { percent: null, at_least: null });
    if (change.page > (home.book.pages ?? Infinity) && !home.ownPages)
      home.book.pages = null;
  }
  Object.assign(entry, change);
  return json(200, entry);
}

async function answerBlurts(request: Request, method: string, path: string) {
  if (!blurts) return refuse(404, 'not_found');
  const [, , , id, act] = path.split('/');
  if (method === 'GET') {
    return json(200, {
      blurts,
      gone,
      newest: 'n',
      start_again: false,
      trending: null,
      ask_again_in: 10,
    });
  }
  if (!id) {
    const sent = (await request.json()) as Pick<Blurt, 'text' | 'book'>;
    posted.push(sent);
    return json(201, aBlurt({ ...sent, id: `own-${++made}`, mine: true }));
  }
  if (act === 'reports') posted.push(await request.json());
  return act === 'hide-person' ? json(200, { gone: [id, 'other'] }) : json(204, null);
}

export const aBlurt = (own: Partial<Blurt>): Blurt => ({
  id: 'b1',
  name: 'Sleepy Peacock',
  picture: '🦚',
  book: catalogue[0]!,
  text: 'The cow is his whole dream.',
  language: 'en-IN',
  spoiler: false,
  felt: 0,
  felt_by_me: false,
  mine: false,
  created_at: new Date().toISOString(),
  ...own,
});

globalThis.fetch = (async (input: Request) => {
  const call = `${input.method} ${new URL(input.url).pathname}`;
  calls.push(call);
  const failure = take(failures, call);
  if (failure?.code === 'offline') throw new TypeError('Network failed');
  if (failure) return refuse(503, failure.code);
  await take(stopped, call)?.until;
  const wait = take(held, call);
  const done = await answer(input, call);
  await wait?.until;
  return done;
}) as typeof fetch;
