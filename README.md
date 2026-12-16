# The Casebook

A study site for the NHSEB (National High School Ethics Bowl) 2026-27 regional case set. All of the site's logic is written in Python and runs in the browser with [PyScript](https://pyscript.net).

**Live site:** https://dongshuhui858-sudo.github.io/ethics-bowl-casebook/

## What it does

- **Home:** the fifteen cases hang in a slow 3D carousel of archival photographs. Click one to open the case.
- **Case text:** read the case, select words to mark them as a key fact, a tension or a question, and write a note beside each mark. Select a word you do not know, such as *charter school*, and choose **Define**: the AI helper explains it and what it means in this case, and you can save it as a key term.
- **Both sides:** every side of the case on one timeline that fills the screen between the header and the section dial (its text grows on taller screens, so the page never scrolls), in the order of its thinker's time: side A's cards above a blue bar, side B's below an orange one, each tagged with its discussion question (choose a question to pick out its two sides). The timeline runs sideways (scroll, or the arrows) and ends where the two colours meet, in a dialectical view that takes something from both. Each quote shows two lines; click it for the rest. **Schools** groups the same thinkers by school. Every side names the thinker it argues from and gives a quote by that thinker, with the work it comes from; click the name for the thinker's card, where the AI helper can say how two thinkers relate. Not happy with how a side is put? Select the words, choose **Rework**, say what is wrong, and pick one of the AI helper's options to replace them. Each option comes the same way: its thinker, the new words and a quote. Ask for a thinker ("I want Lacan's ideas here") and all the options argue from that thinker; the whole side is then rewritten to match, and its thinker and quote change with it (a quote the AI suggests is marked, so you check it before using it in a round). **Restore original** puts back the side's own words, thinker and quote.
- **Thinkers:** 32 thinkers from Plato to Judith Butler in 11 schools. **Network** lays them out along time, one row per school, with lines for who built on, argued against or worked with whom; **Schools** and **Timeline** show the same thinkers grouped or in order. Each thinker's card gives their key idea, their words, who shaped them and whom they shaped, the cases that use them, and the AI helper.
- **Notes:** every mark and note for the case in one place, then your team's argument: where you land, the **logic chain** that gets you there step by step, the strongest point against you and the questions you expect. **Stress-test our argument** has the AI helper play a sharp opposing team: it finds the weak links in the chain, raises objections and asks what a judge might ask.
- **Team notebook:** everyone who joins with the same team code shares one set of marks and notes, saved online in Supabase. The team button in the header shows your team and whether your changes have reached it; without a team it reads **Join a team**, and notes stay in your browser only.
- **Team leader:** whoever creates a team leads it. In **Settings** everyone sees who is in the team and who leads it; the leader also sees each member's AI use (today and the last 30 days) and can set how many AI requests each person may make a day (or turn the AI helper off for someone), set a default for everyone, remove a member, hand the lead to someone else, close the team to new people and change the join code. Only the leader can add, replace or remove the team's OpenAI key.
- **Settings:** the button at the right of the header. Join or change your team, see your team's members (and, as leader, manage them), choose Light (the default), Dark or Automatic, and import the case set.
- **Import cases:** choose the official case set PDF and the site reads it in the browser, splits it into the fifteen cases and fills in the official text and discussion questions. Nothing is uploaded.

Switch between sections, or move to the previous or next case, with the dial at the bottom of each case page.

## How the team notebook works

- Each browser keeps a copy in localStorage, so the site opens fast and keeps working offline.
- Every save is queued and sent to the Supabase table `casebook_items` in the background; without internet the queue waits and is sent later.
- Each mark is its own row and each notes field is its own row, so two people marking at the same time keep both sets of marks. If two people edit the same notes field, the later save wins.
- Joining a team gives your browser its own secret member key; Supabase keeps only a fingerprint (hash) of it. The page sends that key in a request header, and the table's rules only let a member read or change their own team's rows. Nobody can list other teams, and someone the leader removes loses access at once, even if they still know the code. The members, the leader and the leader's controls are in `supabase/members.sql`; the rules are kept there, not in the page.
- Each change is saved under the name of the member who made it, as the team notebook knows them, so nobody can write under someone else's name.
- Teams from before members existed keep working: the first person to open the new version of the site becomes the team's leader, and everyone else becomes a member when they next open it.
- The Supabase key in `py/sync.py` is a publishable key, which is meant to be in a web page.

To set up a new Supabase project, run `supabase/setup.sql`, `supabase/team_keys.sql` and `supabase/members.sql` once in its SQL Editor, in that order, and put the project URL and publishable key at the top of `py/sync.py`.

## How the AI helper works

The page never holds an OpenAI key. The AI helper only does four fixed jobs (define a term, stress-test an argument, suggest other wordings, say how two thinkers relate), so it cannot be used as a general chatbot. It uses the model `gpt-6-luna` and works in one of two ways:

- **On this website (GitHub Pages):** each team's leader adds one OpenAI API key in **Settings**, and everyone in the team uses it. The key is sent once to the Supabase Edge Function `casebook-ai` (`supabase/functions/casebook-ai/index.ts`), which checks it with OpenAI and keeps it encrypted in Supabase Vault (`supabase/team_keys.sql`). Nobody can read it back, not even the leader who added it; Settings shows only its last 4 characters. Each request counts against the daily limit the leader set for that member, and each team gets at most 300 requests a day. Limits count requests (each Define, Stress-test, Suggest options or Ask about two thinkers is one), not dollars: OpenAI bills whoever owns the key, and a monthly budget for the key can be set at platform.openai.com.
- **On your own computer with `run.py`:** if your computer has an `OPENAI_API_KEY` (in the shell profile, for example `.zshrc`), `run.py` answers the AI helper itself with that key (`local_ai.py`), and there is nothing to set in Settings. It only answers this site's own page, so other websites cannot use your key.

To set it up in a new Supabase project: run `supabase/setup.sql`, `supabase/team_keys.sql` and `supabase/members.sql`, and deploy the function. The limits set in Settings apply only on this website; with `run.py`, your own computer's key is used and nothing is counted.

## Run it on your computer

PyScript loads the `.py` files over the web, so opening `index.html` directly does not work. Start a small local server instead:

```
python3 run.py
```

This opens the site in your browser, at http://localhost:8200 or the next free port. It tells the browser not to keep old copies of the files, so a change shows up on the next reload. If your computer has an `OPENAI_API_KEY`, the AI helper uses it.

The first visit needs an internet connection to download Python for the browser.

## Files

| File | What it is |
| --- | --- |
| `index.html` | Home page with the carousel and the index of cases |
| `case.html` | Case page: case text, both sides, notes |
| `thinkers.html` | Thinkers page: the network, schools and timeline of thinkers |
| `css/style.css` | All the styles |
| `py/data.py` | Every case: title, cover photo, retold text, discussion questions, both sides, dialectical view |
| `py/common.py` | Shared pieces: covers, saving notes in the browser |
| `py/sync.py` | The team notebook: sending changes to Supabase, fetching teammates' changes, the team dialog |
| `py/settings.py` | The Settings sheet: team, members and the leader's controls, the team's OpenAI key, light or dark, importing cases |
| `py/ai.py` | Asks the AI helper: `run.py` on your computer, or the Supabase Edge Function with the team's key |
| `supabase/setup.sql` | Creates the team notebook table, its access rules and the AI usage counter in Supabase |
| `supabase/team_keys.sql` | Keeps each team's OpenAI key encrypted in Supabase Vault, readable only by the Edge Function |
| `supabase/members.sql` | Team members and the leader: member keys, who may read which team's rows, the leader's controls and each member's AI limit |
| `supabase/functions/casebook-ai/index.ts` | The Edge Function that holds the OpenAI key and answers the AI helper's four jobs |
| `py/home.py` | The 3D carousel and the index |
| `py/case.py` | Marking text, margin notes, the AI cards, the both-sides timeline and thinker cards, the notes page with the logic chain and stress test, the section dial |
| `py/thinkers.py` | Every thinker: school, dates, key work, key idea, quotes, and who shaped whom |
| `py/thinkers_page.py` | The Thinkers page: the network, schools, timeline and thinker cards |
| `py/importer.py` | Reading the case set PDF with pypdf and splitting it into cases |
| `pyscript.json` | Tells PyScript which Python files to load |
| `run.py` | Starts a local server, opens the site, and answers the AI helper with the key on your computer |
| `local_ai.py` | The AI helper's instructions and OpenAI call for `run.py` (the same instructions as the Edge Function) |

## Credits

- Case titles and the official case text: NHSEB 2026-27 Regional Case Set, UNC Parr Center for Ethics. The text built into the site is a short retelling; import the official PDF to read the real cases.
- Photographs: public domain, from Wikimedia Commons (Library of Congress Photochrom collection, FSA/OWI color photographs, NOAA and others). Each case page credits its photograph.
- Fonts: Fraunces, STIX Two Text and Barlow Condensed, from Google Fonts.
- PDF reading: [pypdf](https://pypi.org/project/pypdf/).
- Team notebook: [Supabase](https://supabase.com).
