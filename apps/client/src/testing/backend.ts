/**
 * A small backend in memory, for tests. Import it before anything else: the client keeps the
 * fetch it finds when it loads. It follows docs/api-contract.md and the backend plan.
 */
import type { Check } from '@/lib/api/checks';
import type { Blurt } from '@/lib/api/blurts';
import type { Circle } from '@/lib/circles';
import type { Settings } from '@/lib/api/settings';
import type { Book, BookMatch, Entry, Recap } from '@/lib/api/types';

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
const NOTHING: Check = {
  kind: 'nothing',
  got: [],
  look_again: null,
  also: [],
  question: null,
  about: null,
  about_entry_id: null,
  photos_left: 3,
};
/** What the book says, and whether the next entries tell an idea of it */
let check = NOTHING;
let telling = false;
const AUTOMATIC: Settings = { language: null, script: null, voice: null };
let settings = AUTOMATIC;
/** Newest first. Null while the window is switched off, like on the live server */
/** Real friends, the names people gave, and who made each invite, by reader */
let friends: [string, string][] = [];
let names: Record<string, string> = {};
let invites: Record<string, { from: string; circle: string | null }> = {};
/** A circle as it is kept. Each person sees it from their own side */
type Shared = Circle['thoughts'][number] & { owner: string };
type Kept = Pick<Circle, 'id' | 'name' | 'book'> & {
  /** Who started it is first */
  people: string[];
  seen: Record<string, string>;
  thoughts: Shared[];
};
let together: Kept[] = [];
let blurts: Blurt[] | null = null;
let gone: string[] = [];
/** What people posted or reported */
export const posted: unknown[] = [];
/** Entries that came with "this begins a new session", by `client_id` */
export const began: string[] = [];

export const backend = {
  reset: () => {
    heard = HEARD;
    check = NOTHING;
    telling = false;
    settings = AUTOMATIC;
    friends = [];
    names = {};
    invites = {};
    together = [];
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
  /** From now on, entries tell an idea, and a check gives this */
  tellIdeas: (next: Partial<Check> = {}) => {
    telling = true;
    check = { ...NOTHING, ...next };
  },
  /** The next call to this address fails. "offline" gives no answer at all */
  failNext: (path: RegExp, code: string) => void failures.push({ path, code }),
  /** The next call to this address does its work, and answers only after `letGo` */
  holdNext: (path: RegExp) => holdIn(held, path),
  /** The next call to this address starts its work only after `letGo` */
  stopNext: (path: RegExp) => holdIn(stopped, path),
  /** Switches the window on, with these in it. Call it again for what comes next */
  blurts: (...now: Blurt[]) => {
    gone = (blurts ?? [])
      .map(({ id }) => id)
      .filter((id) => !now.some((b) => b.id === id));
    blurts = now;
  },
  /** Somebody else has a link. Gives their code */
  someoneInvites: (name: string): string => inviteFrom(someone(name)),
  /** Somebody else opens this link and accepts. Gives who they are */
  someoneAccepts: (code: string, name: string): string => {
    const who = someone(name);
    accept(code, who);
    return who;
  },
  /** Somebody else has a circle, with a link to it */
  someoneStarts: (name: string, circleName: string | null): string => {
    const owner = someone(name);
    const circle = keep(catalogue[0]!, [owner], circleName);
    return inviteFrom(owner, circle.id);
  },
  /** A friend shares a thought in the newest circle */
  someoneShares: (name: string, text: string, hidden = false) => {
    const [circle] = together;
    const owner = circle!.people.find((id) => names[id] === name)!;
    circle!.thoughts.unshift(thought(owner, text, null, hidden));
  },
  circles: () => together,
  /** What others see */
  names: () => Object.values(names),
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

function inviteFrom(owner: string, circle: string | null = null): string {
  const code = `code-${++made}`;
  invites[code] = { from: owner, circle };
  return code;
}

function accept(code: string, who: string) {
  const { from, circle } = invites[code]!;
  friends.push([from, who]);
  const joined = together.find(({ id }) => id === circle);
  if (joined && !joined.people.includes(who)) {
    joined.people.push(who);
    joined.name ??= joined.people.length > 2 ? joined.book.title : null;
  }
  return circle;
}

function keep(book: Circle['book'], people: string[], name: string | null): Kept {
  const circle = { id: `circle-${++made}`, name, book, people, seen: {}, thoughts: [] };
  together.unshift(circle);
  return circle;
}

const thought = (
  owner: string,
  text: string,
  entry_id: string | null,
  hidden: boolean,
): Shared => ({
  id: `thought-${++made}`,
  owner,
  author_id: null,
  author_name: null,
  text,
  hidden,
  entry_id,
  // Each one is later than the one before, also within a millisecond
  created_at: new Date(Date.now() + made).toISOString(),
});

const seenBy = (
  who: string,
  { people, seen, thoughts, id, name, book }: Kept,
): Circle => ({
  id,
  name,
  book,
  started_by_me: people[0] === who,
  members: people
    .filter((one) => one !== who)
    .map((one) => ({ id: one, name: names[one] ?? '' })),
  seen_at: seen[who] ?? new Date(0).toISOString(),
  thoughts: thoughts.map(({ owner, ...one }) =>
    owner === who
      ? one
      : { ...one, author_id: owner, author_name: names[owner] ?? '', entry_id: null },
  ),
});

/** The fake Sarvam finds a spoiler in the same words */
const spoils = (text: string) => /ending|died/.test(text);

async function answerCircles(request: Request, call: string, owner: string) {
  const [method, path] = call.split(' ') as [string, string];
  const [, , , id, part, partId] = path.split('/');
  if (!id && method === 'GET') {
    const mine = together.filter(({ people }) => people.includes(owner));
    return json(
      200,
      mine.map((one) => seenBy(owner, one)),
    );
  }
  if (!id) {
    const wanted = (await request.json()) as {
      book: Circle['book'];
      member_ids: string[];
      name: string | null;
    };
    const everyone = [owner, ...wanted.member_ids];
    const same = together.find(
      ({ people, book }) =>
        book.title === wanted.book.title &&
        people.length === everyone.length &&
        everyone.every((one) => people.includes(one)),
    );
    const circle = same ?? keep(wanted.book, everyone, wanted.name);
    return json(same ? 200 : 201, seenBy(owner, circle));
  }
  const circle = together.find((one) => one.id === id && one.people.includes(owner));
  if (!circle) return refuse(404, 'not_found');
  if (part === 'seen') {
    circle.seen[owner] = new Date(Date.now() + made).toISOString();
    return json(204, null);
  }
  if (part === 'members') {
    const out = partId === 'me' ? owner : partId!;
    if (out !== owner && circle.people[0] !== owner) return refuse(404, 'not_found');
    circle.people = circle.people.filter((one) => one !== out);
    circle.thoughts = circle.thoughts.filter((one) => one.owner !== out);
    return json(204, null);
  }
  if (part === 'thoughts' && method === 'POST') {
    const sent = (await request.json()) as {
      thoughts: { entry_id: string; text: string }[];
      hidden?: boolean;
    };
    for (const { entry_id, text } of sent.thoughts) {
      circle.thoughts.unshift(
        thought(owner, text, entry_id, sent.hidden ?? spoils(text)),
      );
    }
  } else if (part === 'thoughts') {
    const mine = circle.thoughts.find((one) => one.id === partId && one.owner === owner);
    if (!mine) return refuse(404, 'not_found');
    if (method === 'DELETE') {
      circle.thoughts = circle.thoughts.filter((one) => one !== mine);
      return json(204, null);
    }
    Object.assign(mine, await request.json());
  } else {
    Object.assign(circle, await request.json());
  }
  return json(200, seenBy(owner, circle));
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
    const { circle_id } = (await request.json()) as { circle_id?: string };
    const code = inviteFrom(owner, circle_id ?? null);
    return json(201, { code, expires_at: new Date().toISOString() });
  }
  const { code } = (await request.json()) as { code: string };
  const invite = invites[code];
  if (!invite) return refuse(404, 'not_found');
  const { from } = invite;
  const circle = together.find(({ id }) => id === invite.circle);
  if (call === 'POST /v1/invites/open') {
    return json(200, {
      from_name: names[from],
      circle_name: circle?.name ?? null,
      book: circle?.book ?? null,
      people: circle?.people.length ?? null,
    });
  }
  if (from === owner) return refuse(422, 'invalid_input');
  if (!names[owner]) return refuse(409, 'name_needed');
  if (circle && circle.people.length >= 5) return refuse(409, 'circle_full');
  return json(200, { friend_id: from, circle_id: accept(code, owner) });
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
  const owner = request.headers.get('Authorization')?.replace('Bearer ', '') ?? '';
  if (!readers.includes(owner)) return refuse(401, 'unauthorized');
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
  if (path.startsWith('/v1/circles')) return answerCircles(request, call, owner);
  if (call === 'PATCH /v1/me/profile') {
    const { name } = (await request.json()) as { name: string };
    names[owner] = name;
    return json(200, { name, line: '', card_colours: null, card_picture: 'books' });
  }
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
    const book = { ...match, id: `book-${++made}` };
    const saved = { owner, book, entries: [], recaps: [] };
    books.unshift(saved);
    return json(201, withCounts(saved));
  }
  const changed = method === 'PATCH' && /^\/v1\/books\/([^/]+)$/.exec(path)?.[1];
  if (changed) {
    const saved = own.find(({ book }) => book.id === changed);
    if (!saved) return refuse(404, 'not_found');
    const change = (await request.json()) as Partial<Book>;
    Object.assign(saved.book, change);
    if (change.pages !== undefined) saved.ownPages = true;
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
      has_idea: telling,
    };
    saved.entries.unshift(entry);
    if (form.get('new_session') === 'true') began.push(client_id);
    return json(201, entry);
  }
  const checked = /^\/v1\/books\/([^/]+)\/checks$/.exec(path)?.[1];
  if (checked) {
    return own.some(({ book }) => book.id === checked)
      ? json(200, check)
      : refuse(404, 'not_found');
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
  const judged = /^\/v1\/recaps\/([^/]+)\/feedback$/.exec(path)?.[1];
  if (judged) {
    const found = own.some(({ recaps }) => recaps.some(({ id }) => id === judged));
    return found ? json(204, null) : refuse(404, 'not_found');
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
