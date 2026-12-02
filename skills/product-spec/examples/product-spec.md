# Product spec: Repair drop-in board
Version 1 | 2026-12-02 | Status: draft
Builds on: problem brief `problem-brief.json`

Generated from `product-spec.json`. Change the JSON and re-render; do not edit this page.

**Spec check:** 0 blockers, 0 majors, 0 minors.

## Problem
At the weekly bike-repair drop-in, volunteers pick jobs from a paper pile; skilled fixers spend the first hour reading slips, and simple jobs wait behind hard ones.
- Skilled fixers spend the first hour reading slips ([Said] organiser interview)

## Solution
One phone page listing today's repair requests, each with a skill tag and a one-line plain summary of the owner's fault description. ([Said] organiser)

## Goal
Every volunteer can pick a job matching their skill within two minutes of arriving.

## Why this shape (simpler options weighed first)
- rejected (no-new-system): Sort the paper slips into skill piles at the door: fails N2: slips are unreadable and the organiser has no time at the door
- rejected (existing-or-off-the-shelf): A shared spreadsheet with a skill column: fails N1 on phones for this group and cannot summarise the fault text (N3)
- CHOSEN (single-app): One small web page with a request form and today's list: lowest rung that meets every need

## Who it is for
| Id | Role | Opens it when | Job | Done when | Skill level | Device | How many |
|---|---|---|---|---|---|---|---|
| U1 | Volunteer fixer | they arrive at the repair drop-in | pick a job that matches their skill | they have a bike on the stand | mixed repair skill, not technical with software, first visit to the page | own phone, weak wifi | about 12 a session |
| U2 | Organiser | a bike owner hands in a paper slip | enter the request | the job shows on today's list | comfortable with forms | phone or laptop at the door | 1 |

## Success measures
| Id | Measure | Baseline | Target | How measured | Source |
|---|---|---|---|---|---|
| M1 | Time from arrival to a bike on the stand | unknown (organiser says about an hour for skilled fixers) | under 2 minutes for 9 of 10 volunteers | organiser times five volunteers on the first two sessions | stated_by organiser (goal); baseline [Said] |

## Features

### F1: Today's list on a phone
As a volunteer fixer I want today's open jobs on my phone so that I can pick one without reading the paper pile  
Release 1, must; covers N1  
Need: See today's open requests on a phone. Without it: volunteers go back to reading the paper pile, the problem itself
- **F1-A1** (automated) Given the five sample requests are entered, when a volunteer opens the list link on a phone at 390 px width, then all 5 jobs show, newest last, with no sideways scrolling. Check: `python3 -m pytest tests/test_list.py -q`

### F2: Skill tag per job
As a volunteer fixer I want each job tagged beginner, intermediate or expert so that I pick one I can finish  
Release 1, must; covers N2  
Need: See which skill each job needs. Without it: beginners pick hard jobs and stall, skilled fixers keep reading slips
- **F2-A1** (automated) Given the sample requests with known tags in tests/fixtures/tags.json, when the skill rules run, then every tag matches the fixture (5 of 5) and each tag shows the rule that set it. Check: `python3 -m pytest tests/test_skill_rules.py -q`

### F3: One-line fault summary
As a volunteer fixer I want a one-line plain summary of the owner's fault text so that I understand the job at a glance  
Release 1, must; covers N3  
Need: Read a one-line plain summary of the fault. Without it: volunteers read long, messy owner text on a phone, which is most of the delay
- **F3-A1** (automated) Given the five sample fault texts and saved summaries, when the list renders, then each summary is one line of at most 90 characters and says nothing the owner did not write. Check: `python3 -m pytest tests/test_summary.py -q`
- **F3-A2** (automated) Given the model is switched off (SUMMARY_MODE=off), when the list renders, then each job shows the owner's first 80 characters and the badge 'summary unavailable, showing owner's words'. Check: `SUMMARY_MODE=off python3 -m pytest tests/test_summary_fallback.py -q`

### F4: Request form
As the organiser I want a short form for each slip so that a request is on the list within a minute  
Release 1, must; covers N4  
Need: Organiser enters a request in under a minute. Without it: nothing reaches the list; the tool has no data
- **F4-A1** (manual) Given an empty list, when the organiser enters bike, first name and fault text from a sample slip, then the job shows on today's list within 60 seconds of starting. Check: Open the form on a phone; Start a timer and type the first sample slip; Press Add; Open the list and stop the timer when the job shows
- **F4-A2** (automated) Given a fault text of 2,000 characters and an empty first name, when the form is submitted, then the empty name is refused with a message naming the field, and the long text is kept whole. Check: `python3 -m pytest tests/test_form.py -q`

## Screens (the fewest that do the job)
| Id | Screen | Kind | Who | Shows | Features |
|---|---|---|---|---|---|
| S1 | Add a job | form | U2 | Organiser types bike, owner first name, fault text | F4 |
| S2 | Today's jobs | view | U1 | Each open job: bike, skill level first, one-line summary or the owner's words with a badge | F1, F2, F3 |

## Cut list (non-goals)
| Item | Why | Revisit when |
|---|---|---|
| Volunteer sign-in and job claiming | volunteers call out jobs in the room | more than 25 volunteers a session |

## Who does what: code, model, person
| Id | Decision | Done by | Why | If it fails or is unsure | Hand-off rule | Feature |
|---|---|---|---|---|---|---|
| D1 | Which skill tag a job needs | code | keyword rules on the fault text are exact and explainable; the organiser can edit the word list |  |  | F2 |
| D2 | Write a one-line plain summary of the owner's fault text | model | free text is messy and varied; rules cannot shorten it well | show the owner's first 80 characters with the badge | none needed: a volunteer reads the owner's words when unsure | F3 |
| D3 | Which job each volunteer takes | person | volunteers agree jobs out loud in the room; claiming is out of scope |  | volunteers choose in the room | F1 |

## Data it reads and writes
| Item | Reads/writes | Source | Sensitivity | Handling | If lost |
|---|---|---|---|---|---|
| repair requests | both | organiser via the form | personal | owner first name only, no phone numbers; visible to anyone with the list link; deleted after 30 days | database deleted; re-enter from slips |
| saved summaries | writes | summary writer | internal |  | regenerated on next view, or owner's words shown |

## Requirements (non-functional)
| Id | Requirement | From | Test |
|---|---|---|---|
| R1 | Works on the venue's weak wifi | constraint | open the list on a throttled 3G profile; first view in under 4 s |
| R2 | Store owners' first names only, no phone numbers | constraint | python3 -m pytest tests/test_form_fields.py -q (form has no phone field; name field keeps the first word only) |
| R3 | Page weight under 200 KB so it loads on weak wifi | derived from R1 | python3 -m pytest tests/test_page_weight.py -q (total transfer under 200 KB) |
| R4 | Model call: fault text fenced as data; reply length cap; reply escaped before display | safety | python3 -m pytest tests/test_model_fencing.py -q (injection sample stays data; reply escaped, capped at 200 characters) |

## Failure and edge cases
| Id | Kind | When | Tool does | User sees | Test |
|---|---|---|---|---|---|
| E1 | failure | Text model API is down or slow | show the owner's first 80 characters instead of a summary | badge: summary unavailable, showing owner's words | SUMMARY_MODE=off python3 -m pytest tests/test_summary_fallback.py -q |
| E2 | edge | no requests entered yet today | shows an empty list | No jobs yet today. New slips appear here as the organiser adds them. | python3 -m pytest tests/test_list.py -q -k empty |
| E3 | edge | fault text over 2,000 characters or written in another language | summary writer gets the first 2,000 characters; the summary is asked for in English | the one-line summary as usual | python3 -m pytest tests/test_summary.py -q -k long |

## Releases
- **Release 1:** F1, F2, F3, F4; path S1 Add a job -> S2 Today's jobs. Done when: Enter the five sample slips, open the list on a phone in a clean browser and see each job with its skill tag and summary or the owner's words

## Decisions for sign-off
- Store owners' first names only, no phone numbers

## Open questions
- Does the venue wifi block any hosting domains? (owner: organiser)

## Assumptions
- [Assumption] Volunteers have phones with a browser and are happy to open a link (confirm with organiser)
