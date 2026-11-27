# Supabase SQL Editor — paste these one file at a time

These are small chunks of `../supabase_schema.sql` and an `INSERT` version of
`../supabase_seed.sql` (the original `COPY ... FROM stdin` format cannot be run
in the Supabase SQL Editor — it only works with `psql -f`).

## Order (do not skip or reorder)

1. Open **SQL Editor → New query** in Supabase.
2. Paste the entire contents of `schema_part01.sql` → **Run** → wait for *Success*.
3. Repeat with `schema_part02.sql` … `schema_part13.sql`, in order.
4. Then paste `seed_part01.sql` … `seed_part05.sql`, in order.
5. Stop at the first error — later chunks depend on earlier ones.

If a schema chunk fails halfway, start again in a fresh Supabase project rather
than re-running blindly (`CREATE TABLE` will fail if the table already exists).

## Alternative (much easier)

Use `psql` with the Supabase connection string and skip all of these chunks:

```bash
psql "postgresql://postgres.<ref>@aws-0-<region>.pooler.supabase.com:6543/postgres?sslmode=require" -W -v ON_ERROR_STOP=1 -f database/supabase_schema.sql
psql "postgresql://postgres.<ref>@aws-0-<region>.pooler.supabase.com:6543/postgres?sslmode=require" -W -v ON_ERROR_STOP=1 -f database/supabase_seed.sql
```

`psql` prompts for the password; do not put the password in the URL.

These chunks were verified by loading them into a fresh PostgreSQL database —
all 29 tables and all rows imported successfully.
