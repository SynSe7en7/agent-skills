# Design brief: Repair drop-in board
Brief version 1 | 2026-12-02 | from the product spec and the UI spec

Mock up the screens below. Design the simplest thing that lets this audience do the job: the fewest screens and controls, nothing outside this list. Use only the words and sample content given; where a fact is missing, write a [PLACEHOLDER] in brackets, never an invented number or name.

## Who uses it
Volunteer fixer (about 12 a session); Organiser (1). Skill level: mixed repair skill, not technical with software, first visit to the page. Device: own phone, weak wifi. How many: about 12 a session. They open it when: they arrive at the repair drop-in.

**Their job:** pick a job that matches their skill

**The ten-second moment:** Today's jobs, each with its skill level first, so a volunteer can spot one at their level without scrolling.

**Fidelity:** static (separate artboards; no working controls needed)
**Design system:** none named: a plain, readable look with high contrast

## Words to use
| Say this | Never this |
|---|---|
| Job | Request |
| Beginner / Some experience / Expert | skill tier 1/2/3 |
| Owner's words | raw input |

## Screens and states
Make one artboard per screen and state. Name each artboard <screen id>-<state key>, for example S1-normal; title '<screen id> <screen name>: <state key>'. Where a state has exact text, use it word for word.

### S1 Add a job (form, browser)
Purpose: Organiser types bike, owner first name, fault text
Must show: Bike; Owner's first name; What's wrong
The only actions: Add job
- `S1-normal`: The blank form, with each field labelled in the user's words and an example where the format is not obvious
- `S1-error`: A field refused: says which field and how to fix it, keeps everything already typed
- `S1-done`: Saved: says what happens next and offers the next obvious step

### S2 Today's jobs (view, browser)
Purpose: Each open job: bike, skill level first, one-line summary or the owner's words with a badge
Must show: Today's jobs; Beginner; Some experience; Expert; Owner's words
- `S2-empty`: No data yet: says what is missing and the one thing to do next
- `S2-loading`: Work in progress: says what is happening; no blank screen
- `S2-normal`: Realistic content from the sample, including a long name and an awkward value
- `S2-error`: Something failed: says what happened, in plain words, and what to do next
- `S2-badge-summary-unavailable-showing`: badge: summary unavailable, showing owner's words. Exact text: "summary unavailable, showing owner's words"

**Flow:** S1 -> S2

## Sample content (use these, not made-up values)
- Job 1: Blue city bike, owner Ana. Owner's words: 'back brake squeals and doesnt stop well when wet, also the bell fell off last week'. Summary: Back brake weak and noisy; bell missing. Skill: Some experience (rule: word 'brake').
- Job 2: Kids' BMX, owner Sam. Owner's words: 'flat tyre'. Summary: Flat tyre. Skill: Beginner (rule: word 'flat').
- Job 3: Old road bike with a very long description, owner Bartholomew-Christensen. Summary unavailable: show the owner's first 80 characters and the badge. Skill: Expert (rule: word 'gears' plus 'hub').
- Job 4: Folding bike, owner Lee. Summary: Chain slips under load. Skill: Some experience (rule: word 'chain').
- Job 5: Cargo bike, owner Priya. Summary: Front wheel wobbles; spokes loose. Skill: Expert (rule: word 'spokes').

## Trust cues
- the skill tag says which rule set it
- a visible badge whenever the owner's words are shown instead of a summary

## Limits the design must respect
- page weight under 200 KB, so no images or web fonts
- owner first name only on screen

## Do not design
- Volunteer sign-in and job claiming

## Every screen
- Readable at the audience's device width; touch targets at least 44 px on phones.
- Real buttons, links and labelled inputs; text contrast at least 4.5:1; never colour alone to tell states apart.
- An uncertain or needs-a-person result looks different from a confident one.
- Put design decisions in a note on the canvas, not on the screens.

## It will be tested against
- Shown the list for ten seconds, a new volunteer can point to a job at their level.
- A job showing the owner's words looks different from one with a summary, and says why.
- The empty list says what will appear and when.
