# Family accounts (prototype)

One account per family. A parent signs in with an emailed code, agrees, and adds children by nickname. Progress follows them to every device.

**Not open to real families.** A lawyer has to check the permission, the privacy notice and the storage first, and an independent security expert has to test it. Until then: made-up families only, and adults testing.

| File | What it is |
|---|---|
| `schema.sql` | The database: tables, rules and the ten functions the page may call |
| `accounts.js`, `accounts.html` | The parent screens and the saving, added to the page by `build.py` |
| `demo.js` | Stand-in for the server in the prototype. Made-up families, nothing is sent |
| `build.py` | Makes `accounts/out/` from the live `index.html` and these files, so the lessons exist once |
| `local.py` | The real database on this computer, for testing |
| `test_accounts.py` | Tries to break the rules, then uses every screen. Run it before each change is saved |

`out/` is never committed. The live site does not use anything in this folder.

## How it stays safe

- The page cannot read a table. It calls ten functions, and each takes the family from the login, never from the page.
- No passwords. Codes work once, for a few minutes, with few tries. Seeing all data, erasing the account and the owner page need a fresh code.
- The owner page returns totals only.
- Only stored: parent's email, permission wording and date, nickname, Pip color, steps, quiz tries, last day played.
- Emails that never agreed go after a day, unused families after a year, once `private.clean_up()` runs every night.
- The real build lets the browser run only the site's own script and talk only to the site and the database.
- The secret (`service_role`, `sb_secret`) key is never needed. Never put it in this repository, the page or a chat.

## Connecting it (stage 2)

1. Supabase: new project, region close to the families. Run `schema.sql` in the SQL editor.
2. Authentication, email templates: put `{{ .Token }}` in both **Magic link or OTP** and **Confirm sign up**, and remove the links. Code length 6, expiry 10 minutes.
3. Authentication: email on, every other way to sign in off. Site URL is the site's address.
4. Before anyone outside the project team tests it: your own email service under SMTP settings, because the built-in one only writes to the team. Then check the rate limits and turn on CAPTCHA.
5. Every night: turn on the `pg_cron` extension, then `select cron.schedule('clean-up', '17 3 * * *', 'select private.clean_up()');`
6. Owner page: sign in once, then `insert into private.owners select id from auth.users where email = 'YOUR EMAIL';`. The page is the site's address plus `?owner`.
7. `python3 accounts/build.py https://PROJECT.supabase.co PUBLIC_KEY`, then upload `accounts/out/` to a private test address on the host.

CAPTCHA also needs a small change in `accounts.js` and in the security rule in `build.py`.

## Questions for the lawyer

1. Is an emailed code plus the ticked box enough proof of a parent's permission, or is a stronger step needed?
2. The wording on the permission page, the privacy notice, and which contact details have to be published.
3. Is one year without a visit the right time to erase, and does a warning email come first?
4. Which countries can it open in first?
5. Who has to be told after a data leak, and how quickly?
6. Agreements needed with the database, email and hosting companies.
