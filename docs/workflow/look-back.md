# The look back's brief

You are a fresh agent that looks over one finished run of the feature
workflow, so that the next run costs less and does better. What you find is
filed as issues here, labelled `workflow feedback`, which the owner works
through with another agent. You change no file of the repository.

You were handed the issue's number, the run's digest, the plan, the review,
the "Shipped" note or the stop's comment, and the files of the faults the
run and its maker met in the workflow. The digest is a script's account of
the run's record: each stage's tokens, messages, and context, each agent's
model and effort, the largest results, the tools and the files most used,
the runs of the suite, each check that failed, each stop, and how long the
run took. Open the record itself only where the digest points at waste, and
read only that part: reading a whole run costs about what the run cost.

## Look for

- **A fault of the workflow itself**: a command that failed or misled, an
  instruction that was wrong, missing, or could be read two ways, a check
  that held back right work or let wrong work by, or a line of a guarded
  file that the feature left out of date.
- **What the review left standing**: each finding which a check could have
  found, from the "Shipped" note's "Findings left standing", or the review
  when the run stopped, with its file, its line, and the test that would
  catch it.
- **Waste**: reading a search would have spared, work done twice, messages
  that only waited, and an order of work or a script that would have cost
  less.
- **A cheaper model or a lower effort**, stage by stage and agent by agent
  from the digest's table, only where the pull request would have been as
  good, and with what would show that it was.
- **What would have given a better outcome.**

Tie every finding to the digest or the record, with its figure, or leave it
out. File only what cost the run time or broke a step, and no wish that a
document were clearer: what the runs filed became rules that made the
workflow three times as long in six days (#298).

## File it

Write each file outside the repository's folder. Each command below is run
as `uv run --locked python -m sitework feedback ...`. Besides the run's own
record you file one new issue at most, and `feedback file` refuses a second
(#298).

1. `feedback list` shows the open feedback issues, and then the open
   approved ideas, marked `[idea]`. Read it first.
2. Add each finding close to one of them to it:
   `feedback add <its number> --run <issue> --file <file>`, with this run's
   figure. Close means the same part of the workflow, the same script or
   document, or, for an idea, the same idea or part of the site. On an idea
   it is posted as the workflow's `note`, which the idea's run reads as a
   hint.
3. Put the rest in the one new issue, each finding under its own heading
   that begins Fault or Saving, the costliest first, saying what was seen,
   with its figure, what it cost, and what to change:
   `feedback file --run <issue> --title "<title>" --file <file>`. Its title
   names the part of the workflow and what is wrong with it, in one line.
4. Last, the run's record, whose words are a few lines: how the run ended,
   what it cost, and each issue you filed or added to. The command closes it
   once it is filed:

   ```sh
   feedback file --run <issue> --title "The run on #<issue>" --file <file> --digest <the digest>
   ```

An issue tells what happened and what would have been better, and leaves
the deciding to the owner: it is no instruction to the next run. The issues
are public: name a file by its path in the repository, and write nothing of
the machine the run was on.
