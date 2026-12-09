# Dinner Circle

A shared daily dinner board for Hima, Mouni, and M K. Pick a name and choose whether you're joining; submitting the same name again updates that day's response. The board refreshes automatically every 30 seconds.

## Streamlit version (no database)

The Streamlit version shares check-ins in memory between users of the same running app instance. **All responses are lost when the app restarts, sleeps, is redeployed, or its cache is cleared.** Multiple running instances do not share responses. The board automatically resets at midnight in the configured time zone.

Friends create a four-digit PIN on their first check-in, using an individual invitation code. The app stores a salted scrypt PIN hash in a private Google Sheet, not the PIN itself. Each subsequent check-in requires that friend's PIN. The public board is still visible to anyone with its link, but the shared clear button is disabled. A friend can change their own response.

### Set up PIN protection

1. Create a private Google Sheet with a worksheet named `PINs`. Set cells A1:C4 as follows; leave the salt and pin_hash cells blank:

   | name | salt | pin_hash |
   | --- | --- | --- |
   | Hima | | |
   | Mouni | | |
   | M K | | |

2. Enable the Google Sheets API, create a Google Cloud service account and its JSON key, and share the sheet **as Editor** with that service account. See [Streamlit's private Google Sheets guide](https://docs.streamlit.io/develop/tutorials/databases/private-gsheet). Keep the sheet private.
3. Generate three distinct invitation codes, for example by running `python -c "import secrets; print(secrets.token_urlsafe(24))"` three times. Send each code privately to its intended friend. Anyone with a friend's invitation can claim their name before they do.
4. Configure Streamlit secrets (in Community Cloud app settings, or locally in `.streamlit/secrets.toml`, which must never be committed):

   ```toml
   DINNER_TIME_ZONE = "America/Chicago"

   [pin_sheet]
   spreadsheet_id = "YOUR_SHEET_ID"
   worksheet = "PINs"

   [invitations]
   Hima = "FIRST_GENERATED_INVITATION"
   Mouni = "SECOND_GENERATED_INVITATION"
   "M K" = "THIRD_GENERATED_INVITATION"

   [gcp_service_account]
   # Paste the service account JSON's fields here as TOML.
   type = "service_account"
   project_id = "YOUR_PROJECT_ID"
   private_key_id = "YOUR_KEY_ID"
   private_key = "YOUR_PRIVATE_KEY"
   client_email = "YOUR_SERVICE_ACCOUNT_EMAIL"
   client_id = "YOUR_CLIENT_ID"
   token_uri = "https://oauth2.googleapis.com/token"
   ```

The private key must retain the newline escapes from the JSON key file. Do not send PINs, invitation codes, or service account keys through chat or commit them to Git. The app fails closed if configuration or the sheet is unavailable. The Google Sheet must be editable only by trusted administrators and the service account; four-digit PINs are weak, and access to hashes enables offline guessing.

The app temporarily locks a name after five incorrect PIN or invitation attempts for 15 minutes. This limit is in memory and resets on restart. The app is designed for **one instance only**; Google Sheets does not provide an atomic first-claim operation across multiple app instances. To reset a forgotten PIN, the owner clears that person's `salt` and `pin_hash` cells and changes their invitation code in Streamlit secrets before privately sharing the new code.

With Python 3.10 or newer and secrets configured:

```sh
pip install -r requirements.txt
DINNER_TIME_ZONE=America/Chicago streamlit run streamlit_app.py
```

For [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud), push this project to GitHub and deploy `streamlit_app.py` with `requirements.txt` in the same folder. To set the group's time zone, add `DINNER_TIME_ZONE = "America/Chicago"` in the app's advanced settings under Secrets. Otherwise it defaults to `UTC`. The deployment is not created by this repository.

The original Node.js version described below is separate and does not provide PIN protection; do not expose it publicly.

## Original Node.js version

The instructions below describe the original Node.js version, which uses SQLite. It is separate from the database-free Streamlit version.

## Run locally

Requires Node.js 24 or newer. No packages need to be installed.

```sh
DINNER_TIME_ZONE=America/Chicago npm start
```

Visit http://localhost:3000. Responses are saved in `data/dinner.sqlite`. The time zone defaults to `UTC` if `DINNER_TIME_ZONE` is not set; use an [IANA time zone](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones) to make sure the day changes at the right local midnight.

## Put it online

Deploy this folder to a Node.js host that supports a **persistent disk**, and run `npm start` with Node.js 24 or newer. Set:

- `PORT`: supplied by most hosting providers (defaults to `3000`).
- `DINNER_TIME_ZONE`: your group's IANA time zone, for example `America/Chicago`.
- `DATABASE_PATH`: a SQLite file on the persistent disk, for example `/data/dinner.sqlite`. The process must have permission to create and write to the directory.

Use one running instance and a persistent disk: ephemeral filesystems lose responses on restart or redeployment, and separate instances with separate disks won't share responses. Back up the database as appropriate. The app does not set up hosting or a public URL for you.

**Privacy:** There are no accounts or passwords. Anyone who can reach the site can see the board, submit or change a response under any name, or clear today's board. Share the link only if everyone is comfortable with that; use an access-controlled host or add authentication before exposing sensitive information.

## Test

Run `npm test`.

For the Streamlit version, run `python -m unittest discover -s test -p 'test_*.py'`.
