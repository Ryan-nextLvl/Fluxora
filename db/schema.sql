create extension if not exists vector with schema extensions;

create table if not exists notes (
  id bigint generated always as identity primary key,
  vault text not null,
  path text not null,
  title text not null,
  content_hash text not null,
  indexed_at timestamptz not null default now(),
  unique (vault, path)
);
create table if not exists chunks (
  id bigint generated always as identity primary key,
  note_id bigint not null references notes(id) on delete cascade,
  idx int not null,
  heading text,
  content text not null,
  embedding extensions.vector(768) not null,
  unique (note_id, idx)
);
create index if not exists chunks_embedding_hnsw on chunks using hnsw (embedding extensions.vector_cosine_ops);
create table if not exists links (
  note_id bigint not null references notes(id) on delete cascade,
  target text not null,
  primary key (note_id, target)
);
create table if not exists sync_runs (
  id bigint generated always as identity primary key,
  vault text not null,
  finished_at timestamptz not null default now(),
  created int not null, updated int not null, removed int not null,
  unchanged int not null, skipped int not null, errors int not null,
  error_details jsonb not null default '[]'
);
alter table notes enable row level security;
alter table chunks enable row level security;
alter table links enable row level security;
alter table sync_runs enable row level security;
revoke all on notes, chunks, links, sync_runs from anon, authenticated;
