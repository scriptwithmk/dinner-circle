# Dinner Circle

A shared daily dinner board for Hima, Mouni, and M K. Pick a name and choose whether you're joining; submitting the same name again updates that day's response. The board refreshes automatically every 30 seconds. Use **Clear board** to delete today's responses after confirmation; earlier days are unaffected.

## Streamlit version (no database)

The Streamlit version shares check-ins in memory between users of the same running app instance. **All responses are lost when the app restarts, sleeps, is redeployed, or its cache is cleared.** Multiple running instances do not share responses. The board automatically resets at midnight in the configured time zone.

With Python 3.10 or newer:

```sh
pip install -r requirements.txt
DINNER_TIME_ZONE=America/Chicago streamlit run streamlit_app.py
```

For [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud), push this project to GitHub and deploy `streamlit_app.py` with `requirements.txt` in the same folder. To set the group's time zone, add `DINNER_TIME_ZONE = "America/Chicago"` in the app's advanced settings under Secrets. Otherwise it defaults to `UTC`. The deployment is not created by this repository.

There are no accounts: anyone with access can post as any of the three friends or clear the board. Restrict access if needed.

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
