# Architecture: Repair drop-in board

**Goal:** Every volunteer can pick a job matching their skill within two minutes of arriving.  
**Users:** Volunteer fixer (about 12 a session, own phone, weak wifi); Organiser (1, phone or laptop at the door)  
**Scale:** users Volunteer fixer: about 12 a session; Organiser: 1, records about 30 requests a session, requests low: about 12 phones opening one page (stated by user)  
**Check:** PASS, 1 warnings.

## What this answers

**Problem:** At the weekly bike-repair drop-in, volunteers pick jobs from a paper pile; skilled fixers spend the first hour reading slips, and simple jobs wait behind hard ones. ([Said] organiser interview)  
**Proposed solution:** One phone page listing today's repair requests, each with a skill tag and a one-line plain summary of the owner's fault description. ([Said] organiser)  
**Preferred stack:** language: Python, web: Flask, server-rendered HTML, host: serverless function host, database: managed Postgres, model: text model API via server-side client, scheduler: host scheduler, secrets: host secret store, tests: pytest (stack.example.json)

| Need | What | From | User-facing | Met by |
|---|---|---|---|---|
| N1 | See today's open requests on a phone | user | True | app, db, today-s-jobs |
| N2 | See which skill each job needs | user | True | rules, today-s-jobs |
| N3 | Read a one-line plain summary of the fault | user | True | model-d2, today-s-jobs |
| N4 | Organiser enters a request in under a minute | user | True | add-a-job, app |
| N5 | Works on the venue's weak wifi | constraint | False | today-s-jobs |
| N6 | Store owners' first names only, no phone numbers | constraint | False | add-a-job, app |
| N7 | Page weight under 200 KB so it loads on weak wifi | constraint | False | today-s-jobs |
| N8 | Model call: fault text fenced as data; reply length cap; reply escaped before display | constraint | False | app |

## Simplest workable option (first principles)

| Rung | Option | Chosen | Rejected because |
|---|---|---|---|
| no-new-system | Sort the paper slips into skill piles at the door | False | fails N2: slips are unreadable and the organiser has no time at the door |
| existing-or-off-the-shelf | A shared spreadsheet with a skill column | False | fails N1 on phones for this group and cannot summarise the fault text (N3) |
| single-app | One small web page with a request form and today's list | True |  |

## Components and data flow

```mermaid
flowchart LR
  c_add_a_job["Add a job"]
  c_today_s_jobs["Today's jobs"]
  c_model_d2{{"Summary writer"}}
  c_app["App server"]
  c_rules["Skill rules"]
  c_db[("Database")]
  c_add_a_job -->|"bike, owner first name, fault text"| c_app
  c_app -->|"fault text"| c_rules
  c_rules -->|"skill level and the rule that set it"| c_app
  c_app -->|"fault text fenced as data"| c_model_d2
  c_model_d2 -->|"one-line summary (escaped, capped at 200 characters)"| c_app
  c_app -->|"job row with skill level and summary or none"| c_db
  c_today_s_jobs ==>|"page request"| c_app
  c_db -->|"today's jobs"| c_app
  c_app -->|"rendered list under 200 KB"| c_today_s_jobs
```

| Id | Kind | Runs on | Does | Serves | Without it |
|---|---|---|---|---|---|
| add-a-job | ui | browser form | Organiser types bike, owner first name, fault text | N4, N6 | the organiser has no way to put a slip on the list |
| today-s-jobs | ui | browser | Each open job: bike, skill level first, one-line summary or the owner's words with a badge | N1, N2, N3, N5, N7 | volunteers have nothing to open |
| model-d2 | model | text model API (outside service) | Write a one-line plain summary of the owner's fault text | N3 | volunteers read the owner's raw fault text |
| app | api | serverless function host | Takes the form, calls the rules and the summary writer once per job, saves the row, renders the list; holds all keys | N1, N4, N6, N8 | keys would sit in the browser and form input would go unchecked |
| rules | code | serverless function host | Keyword rules on the fault text set the skill level; the word list is a file the organiser can edit | N2 | no skill level, so volunteers are back to reading every slip |
| db | store | managed Postgres | Holds today's jobs with skill level and saved summary | N1 | the serverless host keeps no disk, so jobs vanish between requests |

## Fit with the preferred stack

| Component | Uses | Fits | Gap or note |
|---|---|---|---|
| add-a-job | Flask, server-rendered HTML | yes |  |
| today-s-jobs | Flask, server-rendered HTML | yes |  |
| app | Flask, server-rendered HTML | yes |  |
| rules | Python | yes |  |
| model-d2 | text model API via server-side client | yes |  |
| db | managed Postgres | partial | free tier pauses after a week idle |

## Thinnest end-to-end path (build first)

add-a-job -> app -> db -> app -> today-s-jobs  
**Done when:** Enter the five sample slips, open the list on a phone in a clean browser and see each job with its skill tag and summary or the owner's words

## Trust boundaries

| Boundary | Between | What crosses | How it is checked |
|---|---|---|---|
| Form | add-a-job, app | organiser's typed text | organiser passcode; length caps; name field keeps the first word only; no phone field |
| Page | today-s-jobs, app | requests from the public link | read-only list endpoint, rate limit |
| Model call | app, model-d2 | fault text out, summary back | fault text fenced as data; reply length cap; reply escaped before display |
| Database | app, db | SQL over TLS | server-only connection string, parameterised queries |

## Secrets (names only, never values)

| Variable | Used by | Lives in | Never in | If leaked |
|---|---|---|---|---|
| MODEL_API_KEY | app | host-secret-store | browser, repo, logs | spend on the model account; revoke in the provider console, monthly cap set |
| DATABASE_URL | app | host-secret-store | browser, repo, logs | read and write of today's jobs; rotate the password |
| ORGANISER_PASSCODE | app | host-secret-store | browser, repo, logs | anyone can add jobs; change it |

## State: one source of truth per item

| Item | Source of truth | Copies (refresh) | Lost if |
|---|---|---|---|
| repair requests | db | none | database deleted; re-enter from slips |
| saved summaries | db | none | owner's words shown with the badge |

## Hosting fit: serverless function host plus managed Postgres, both free tier

| Limit | Value | Fits | Mitigation | Source |
|---|---|---|---|---|
| timeout | about 10 s per request on the free plan | yes | summary call capped at 6 s, made once at submit, never on page view | host docs, to confirm at setup |
| cold_start | 1 to 3 s after idle | yes | loading state on the list; page under 200 KB | measured on first deploy |
| disk | read-only except a temp folder that is wiped | yes | every job goes straight to the database | host docs, to confirm at setup |
| db_connections | small direct-connection limit; pooler offered | unknown | use the pooled connection string | database docs, to confirm at setup |
| sleep | free database pauses after about a week idle | no | health check page shows paused; organiser opens it the day before a session | database docs, to confirm at setup |

## Fallbacks for outside dependencies

| Dependency | Failures | Timeout s | Fallback | User sees |
|---|---|---|---|---|
| Text model API | down, slow, wrong, quota | 6 | show the owner's first 80 characters with the badge | badge: summary unavailable, showing owner's words |
| Database | down, slow, paused | 5 | list shows its error state; the form keeps what was typed | Couldn't get today's jobs. |

## Decisions

| Id | Choice | Why | Would change if | Reversal |
|---|---|---|---|---|
| D1 | Write the summary once when the job is added and save it | keeps page views off the model and inside the timeout; 30 calls a session at most | owners edit their fault text after it is entered | low |
| D2 | Managed Postgres as the only store | the serverless host keeps no disk; one source of truth | the group runs it on one laptop with no hosting | medium |
| D3 | Skill level by keyword rules in code; the model only writes the summary | exact, explainable and editable by the organiser | rules miss more than 1 in 5 jobs on real slips | low |
| D4 | Passcode on the form, no accounts; the list is a public read-only link | one organiser, 12 readers; claiming is out of scope | job claiming comes back (more than 25 volunteers) | low |

## Deferred on purpose

| Item | Why not now | Bring back when |
|---|---|---|
| Volunteer sign-in and job claiming | volunteers call out jobs in the room | more than 25 volunteers a session |

## Open questions

- Does the venue wifi block any hosting domains?

## Check findings

- warning hosting db_connections: unverified; check the host's docs before building on it
