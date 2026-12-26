# Decision Log

## The user and the problem, in my own words

PropertyTrust is for people who need to combine property information received from multiple sources. Incoming records can contain inconsistent formatting, missing values, incorrect values, and unreliable IDs. The goal is to make the data easier to trust by normalizing it, identifying potential problems, preserving the original information, and allowing a person to review important decisions.

## Five decisions I made

1. **Decision: Match records using normalized address, city, and state.**  
   **Options:** Trust incoming IDs, match by address alone, or use a combination of normalized address, city, and state.  
   **Why:** Incoming IDs are not reliable across sources. Using the normalized location fields provides a more meaningful basis for identifying potential duplicate properties.

2. **Decision: Preserve raw source data alongside normalized data.**  
   **Options:** Replace incoming values with cleaned values or retain both versions.  
   **Why:** Keeping the original data makes changes traceable and allows a reviewer to compare the source value with the normalized value.

3. **Decision: Send questionable records to a human review queue.**  
   **Options:** Automatically accept every normalized value or flag uncertain records for review.  
   **Why:** Missing values, conflicts, and outliers should not be silently treated as correct. Human review provides control over important data decisions.

4. **Decision: Use Django REST Framework for the backend and Angular for the frontend.**  
   **Options:** Build the application as one integrated framework or separate the frontend and backend.  
   **Why:** This separation provides a clear API boundary between data processing and the user interface.

5. **Decision: Deploy the frontend and backend using Render with a PostgreSQL database.**  
   **Options:** Keep the application local or deploy the application and database.  
   **Why:** A deployed application with persistent database storage makes it possible to demonstrate the complete workflow and verify that decisions survive page refreshes.

## Assumptions

- Records describing the same property can be identified using normalized address, city, and state.
- Source IDs may be inconsistent or duplicated.
- Differences in ZIP codes should not automatically prevent a potential property match.
- Missing values and unusual prices require review rather than automatic correction.
- The challenge dataset is synthetic and does not represent real customer property data.

If address information is incomplete or properties share the same address, a more advanced matching process and additional review would be needed.

## What I cut

I focused on the required import, normalization, duplicate detection, issue flagging, review, and export workflow.

I did not build a production-grade property valuation system, external property data integrations, advanced fuzzy matching, user authentication and role management, or a large-scale monitoring system. These were outside the essential scope of the 24-hour challenge.

## What broke

During deployment, a database migration file was missing from the Git repository. This caused a production database/schema issue. I identified the missing migration, added it to the repository, pushed the change, and redeployed.

The frontend review workflow also needed additional changes so successful review actions were reflected in the interface. I checked the behavior using the deployed application.

## Hosting and cost

- **Frontend:** Render — `https://propertytrust-frontend.onrender.com`
- **Backend:** Render — `https://propertytrust-api.onrender.com`
- **Database:** PostgreSQL hosted through Render.
- **Monthly cost:** [Check the actual Render plan and billing dashboard before entering this figure.]

At 1,000 users, the first likely pressure points would be database capacity, API request volume, concurrent imports, and background processing. The application would need load testing, monitoring, and potentially additional infrastructure before claiming it can support that scale.

## If I had one more week

1. Expand automated tests for normalization, duplicate matching, outlier detection, and review decisions.
2. Improve matching for incomplete addresses and add clearer explanations for conflicts and flagged values.
3. Add authentication, reviewer permissions, and better production monitoring.