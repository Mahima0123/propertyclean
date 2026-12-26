# AI Log

## Tools I used

- **ChatGPT:** Used for planning the PropertyTrust application, discussing the data-cleaning approach, troubleshooting deployment issues, and preparing the assessment documentation.

## Three prompts that mattered

1. **Build the messy property data workflow.** I wanted to turn the challenge requirements into a working application that could ingest property records, normalize fields, detect duplicates, and identify records needing human review. I used the suggestions to guide the backend and frontend implementation.

2. **Handle unreliable incoming property IDs and duplicate records.** I wanted records to be matched using normalized address, city, and state rather than trusting source IDs. I used this approach so records from different sources could be grouped by property location while preserving their original source data.

3. **Fix the deployed review workflow.** I wanted upload, review, approval, editing, and CSV export to work reliably in the deployed application. I used the debugging suggestions, deployed the changes, and manually tested the workflow.

## Where the AI was wrong

Some earlier frontend changes did not fully resolve the review queue's update behavior. I caught this by testing the deployed application rather than assuming the code was correct. The frontend was revised to update its state after successful actions and refresh the review queue.

I also encountered a deployment issue because a migration file was not included in the Git repository. I identified the missing migration, added it to the repository, and redeployed.

## How I verified the work

I tested the deployed application using the supplied synthetic challenge CSV.

- Uploaded the 187-row dataset successfully.
- Checked that duplicate groups were detected.
- Confirmed that records with issues appeared in the review queue.
- Approved a review item and checked that it remained resolved after refreshing.
- Edited a review item and checked that the change persisted after refreshing.

## What I did without AI

I made the final product and scope decisions, deployed the application, tested the live workflow, and checked whether the behavior matched the assessment requirements. I decided to preserve source information and use human review for questionable records rather than silently treating every discrepancy as correct.

I did not rely on AI-generated code or data-cleaning decisions without reviewing the implementation and testing the result.

## Full history

- AI tool: ChatGPT
