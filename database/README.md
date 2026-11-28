# Database for Supabase

Plain-SQL export of `fair_trade_db`, ready to paste into Supabase.

See [ERD.md](ERD.md) for the entity relationship diagram of all 29 tables and
55 foreign-key relationships (renders directly on GitHub). Static versions:
[ERD.png](ERD.png) and [ERD.pdf](ERD.pdf).

| File | What it contains |
|---|---|
| `supabase_schema.sql` | Schema only: 29 tables, 83 indexes, 55 foreign keys, Django migration history |
| `supabase_seed.sql` | Data only: all rows for the 29 tables, plus sequence resyncs (`setval`) |

Both files were produced with `pg_dump --no-owner --no-privileges`, so no
`OWNER TO` statements, no roles, and no `DISABLE TRIGGER` statements — they run
as-is in the Supabase SQL editor.

## Import order (important)

1. In Supabase: **SQL Editor → New query**.
2. Paste all of `supabase_schema.sql` → **Run**.
3. Paste all of `supabase_seed.sql` → **Run**.
4. (Optional) **Authentication → Providers** if you want email login; Django
   stores its own passwords (`pbkdf2_sha256`), so Supabase Auth users are not
   affected by this dump.

The seed also resynchronises every sequence, so new rows created after import
will not collide with seeded IDs.

## Connecting the Django app (Render) to Supabase

Set these environment variables (never commit real values — `.env` is
git-ignored):

```
POSTGRES_HOST=db.<project-ref>.supabase.co
POSTGRES_PORT=5432
POSTGRES_DB=postgres
POSTGRES_USER=postgres
POSTGRES_PASSWORD=<Supabase DB password>
PGSSLMODE=require
```

Notes:

- Supabase's connection pooler uses port `6543` (transaction mode) — use
  `5432` only for direct connections from allowed IPs.
- The dump loads the demo login accounts described in `Demo Logins.txt`
  (demo password: `FairTradeUG-demo`).
- Local development is unaffected: without these variables the app keeps
  using the settings in `config/settings.py`.
