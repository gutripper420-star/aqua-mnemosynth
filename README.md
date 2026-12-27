# aqua-mnemosynth
Aqua Mnemosynth: a mythotechnical system for symbolic computation, PHCA analysis, recursive inference, and liability-risk modeling.

## Storage

The ledger uses a local SQLite file by default. Set `DATABASE_URL` to use Postgres (for example Supabase) instead; apply `supabase/migrations` first. The backend should connect as `mnemosyne_app`, which can only read and add rows. Existing SQLite entries are not copied over.

To run the tests against Postgres as well, set `TEST_DATABASE_URL` to a throwaway database: the tests drop its `mnemosyne` schema.
