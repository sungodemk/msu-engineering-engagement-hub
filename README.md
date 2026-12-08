## Name
Michigan State University Engineering Engagement Hub 

## Description
Our Engineering Engagement Hub brings these sources into one connected view of every company and contact, through a single intuitive platform.
Our system builds a relationship graph, through which partner connections between people, programs and university units are readily available. The temporal graph shows the college’s engagement with a company over an extended period, and summary of main touchpoints. This enables staff to quickly see when a partnership is growing or shutting down.
The front end uses React with CSS. The back end is a Python Flask RESTful service backed by a PostgreSQL database. Cytoscape.js renders the relationship graphs.


## Visuals
[![Architecture diagram](https://gitdiagram.com/diagram-badge.svg)](https://gitdiagram.com/sungodemk/msu-engineering-engagement-hub?utm_source=readme&utm_medium=badge)

## Installation
### Requirements
- Docker Desktop (it must be running before any docker command)
- Git
- The Firebase service-account key file (firebase-key.json)
- Optional: a RESEND_API_KEY for password reset emails. Without it the app still runs and only prints a warning.

Everything runs inside Docker, so Python, Node and Postgres do not need to be installed. Do not run npm install in the repo root.

## Firebase Admin Key (required for login)
The backend uses a Firebase service account key to verify user logins. This key is a secret, so it is **not** in the repo. Each developer needs a copy in their local `backend/` folder.

### Get access to the Firebase project
1. Go to firebase and create an account 
2. Set up new project 
3. Create a console and go to the authorization tab and generate a Key 
(Only one Team member needs to do this and send key to anyone who needs it)

### Run it locally
1. Create firebase account
2. Clone the repository from MSU GitLab and open the project folder. 
3. Place firebase-key.json in the backend folder.
4. Build and start everything, loading the synthetic data:
```
docker compose --profile seed up -d --build
```
4. Wait for the seed to finish. It is done when this shows "Stored person matches:":
```
docker compose logs seed --tail 5
```
5. Open http://localhost:5173 (the Flask backend runs on http://localhost:8080).

A plain `docker compose up -d` starts the app with an empty database, so use `--profile seed` the first time and after every reset.

### First admin account
1. Sign up on the website. New accounts start as inactive viewers.
2. Make your account an active admin in the database:
```
docker exec engagement-hub-db psql -U postgres -d engagement -c "UPDATE users SET role = 'admin', is_active = true WHERE email = 'your-email@msu.edu';"
```
3. After that, approve new accounts and assign roles from the Account Management page.

### Reset the local database
This wipes the local data and reloads the synthetic data. Accounts are wiped too, so repeat the first admin steps afterward.
```
docker compose down -v
docker compose --profile seed up -d --build
```

### Shared database and deployment
- The deployed site uses a Vercel frontend, a Render backend and a shared Supabase database. Pushing to main redeploys the code automatically.
- New migrations are not applied automatically. After pushing a migration, apply it to Supabase with a .env file containing the Supabase DATABASE_URL:
```
docker compose run --rm migrate --migrations-dir /db/migrations --no-dump-schema up
```
- Never run `--profile seed` or a plain `docker compose up` while that .env file exists. That reseeds the shared database and wipes every Match Review decision.
- Never commit the .env file.

## Use Cases 

### Use Case 1: Identifying Dormant Companies for Outreach

**Example:** A Director of Communications is looking to identify dormant companies that may be worth reconnecting with. They can use the **Portfolio** and **Company** pages to review company information, examine graphs to understand engagement history, and generate **PDF reports** to support outreach decisions.

### Use Case 2: Managing and Consolidating Company Relationships

**Example:** A Relationship Manager is reviewing an organization's existing relationship with Michigan State University. They can use the **Stewardship Queue** to identify and merge duplicate company records, ensuring that the organization's information is consolidated and accurate. After resolving the duplicates, they can navigate to the **Company** page to review the updated information and gain a clearer understanding of the organization's relationship with MSU.

### Use Case 3: Planning a Recruiting Event

**Example:** A university staff member is organizing a recruiting event for a specific university unit and needs to identify relevant companies and individuals to invite. They can use the **Dashboard** to explore recruiting information and identify potential participants. They can then navigate through the **Company** and **Person** pages to review their connections to the unit and add notes to a person's record to document relevant information for the event.

## Technical Guide


Persons:
this page was made by Emmanuel Koshy. The user can get to any person's page through search, portfolio, or company page. 
Inside the person page, the user can see a person's details like their current title, company, location, email, and the MSU staff member who owns the relationship. The user can also see the alumni record (degrees, college, class year), the capstone projects they were a part of, a engagement summary, their affiliation history, and their activity history from all data sources.

Major functions:
- list_persons():
    list all people and their current affiliations and award types.
- get_person(person_id):
    Gets the person's details, current affiliation, affiliation history, activities, relationship owner, degrees and capstone projects linked to each persons ID. This includes data from any records merged into this persons ID.
- get_notes(person_id):
    Gets all notes for the person (newest). Notes are tied to the person's source record instead of their entity ID, so they are kept when the seed runs again or records are merged.
- add_note(person_id):
    Saves a note with a date, title and body from the user. This requires the is user logged in.
- delete_note(note_id):
    delete a note that was created already
- downloadPdf():
    Builds a PDF report of the person with react-pdf (PersonReport.jsx), including the alumni record, capstones, engagement summary, affiliation and activity history, and notes, with page numbers. The PDF library only loads when the button is clicked, so it does not slow down the page.

Dashboard:
this page was made by Emmanuel Koshy. It gives the user one place to track companies they follow. The user opens the followed companies pop up from the right side to search their followed companies and filter by industry. For the selected companies, the user can switch between temporal graphs (activity over the years) and relationship graphs (contacts, MSU units and staff tied to the company), shown side by side. Underneath the graphs, a combined activity timeline lists every activity from the selected companies, which the user can filter by activity type and industry.

Major functions:
- loadFollows():
    Gets the companies the logged-in user follows (/api/me/follows) and selects the first three so the page is not empty on first load.
- loadCompanyDetails(company_id):
    Gets the temporal and relationship data for each selected company. Each company is only fetched once, so switching selections or      graph types does not repeat requests.
- colorFor(company_id):
    Gives each selected company a color based on its position in the selection, used in the legend, graph cards and combined activity timeline.


Company:
This page is made by Zhixiang Miao, the user can get access to any company page through portfolio page. 
Inside the company page, the user can see specific details of the company like its location, relationship owner, and industry. 
The user can also view the activities, tasks for MSU and their assignees, research awards, capstone teams, and company contacts.
The graphs are also accessible to visualize the activities throughout years with the company and view the connecting relationships with the company. 

Fixtures and major functions: 
Company fixtures loads important fixtures for the company page: 
- Contact dates which also includes the latest contact date. 
- inbound and outbound. 
- Load data for activity timelines. 
- Load data for tasks of MSU (or action items). 

Major functions: 
- list_companies(): 
    Gets a list of companies. 
- get_company(company_id):
    Gets a specific company from a list of companies based on the company_id. 
- days_passed():
    Calculates the days passed since date indicated, for example, the last contact date. 
- temporal(company_id): 
    The backend function that gets the activity with details of the company that matches the company_id for the activity timeline. 
- log_activity(company_id):
    The backend function that handles the log activity form in the company page that matches the company_id of the function argument for save and display the logged activity. 
- delete_logged_activity(company_id):
    Can delete the logged activity from the company page that matches the company_id. 
- active_research_awards(company_id):
    Loads all active research awards of the company page that matches the company_id. 
- all_research_awards(company_id):
    Loads all possible research awards for a specific company based on company_id.

Stewardship Queue:
This page (named Match Review in the sidebar) is made by Aayush Jagtap. It is where staff decide whether two records from different sources (Salesforce, Kuali, Handshake, and seperate spreadsheets) are the same company or person. 
Each card shows both records side by side, with the match score and the reasons behind it (for example same email, shared degree, same city). Staff can Accept or Reject each card. Accepting merges the two records so every page shows them as one, and rejecting keeps them separate. 
The Recently Reviewed table lists every decision and who made it, and any staff decision can be undone. The Discarded Matches page shows the highest scoring pairs the matcher rejected, so staff can still accept one if the matcher got it wrong. 

Fixtures and major functions: 
Match Review uses the matches stored when the seed runs: 
- Person matches from person_matcher.py, which compares people with the same last name and scores them on first name, city, degree, current employer, email and class year. 
- Person pairs scoring 0.90 or higher are auto-accepted and merged. Pairs from 0.60 up to 0.90 go to the queue, and pairs below 0.60 go to Discarded Matches. 
- A match on only a first initial always goes to the queue. 
- Decisions already made by staff are kept when the matcher runs again. 

Major functions: 
- stewardship_queue(): 
    Gets the pending cards and the Recently Reviewed list for the page. 
- discarded_matches(): 
    Gets the 25 highest scoring auto-rejected matches. 
- decide_match(match_id): 
    Records an Accept or Reject from the logged-in user. Accept merges the two records into the Salesforce record, or the lower ID if neither is from Salesforce. Rejecting an auto-accepted match reverses its merge first. Both decisions also close any other pending cards for the same pair. 
- undo_match(match_id): 
    Sends a decision back to pending, moves any merged data back, and reopens the cards that decision closed. 
- merge_persons(survivor_id, duplicate_id, match_id): 
    Moves the duplicate person's activities, job history, degrees and capstone teams onto the surviving record, and marks the duplicate as merged. 
- reverse_merge(match_id, survivor_id, merged_entity_id): 
    Uses the merge log (the entity_merge_moves table) to move every row back to where it was before the merge. If a later merge built on this one, the later merge has to be undone first. 
- find_related_pending_ids(match_id, final_entities): 
    Finds other pending cards whose two records now point to the same pair, so they close together with the decision. 
- rescore_person(entity_id) / rescore_company(entity_id): 
    Rescores a record's pairs after the record is edited on its page. Only machine decisions change, so staff decisions are kept, and a rescored pair goes to the queue instead of merging automatically.

Portfolio:
This page is made by Alvin Zaka, the user can access it from the sidebar and home page. The page displays a corporate portfolio of all the companies that have been added to the database. 
The user can search for a company by name, and filter the results by name, industry, latest activity, and other criteria. Each company is displayed in rows with its name, industry, relationship owner, latest activity, total giving, active research, and recruiting events.
Each of the columns can be sorted in ascending or descending order by clicking on the column header.
A company is marked as dormant when it has no recorded activity in the last 365 days or no activity at all. Dormant companies are highlighted in the table, and the "Show Dormant Only" checkbox hides every other company besides dormant ones.

Major functions:
- isDormant(lastActivityDate): 
    Returns true if the date is empty or older than DORMANT_DAYS (365) days ago. 
- getSortValue(company, key): 
    Converts a column's value into something that can be compared: numbers for giving, research and recruiting, a timestamp for the last activity date, and lowercase text for everything else. Empty values return null so they sort last. 
- handleSort(key): 
    Sorts by the clicked column. Clicking the column that is already sorted flips between ascending and descending, and clicking a new column starts at ascending. 
- arrow(key): 
    Returns the ↑ or ↓ shown next to the header of the sorted column.

Relationship Graph: 
This graph was made by Alvin Zaka, and it is displayed in the relationship graph page and the company page. It is built with Cytoscape.js and shows four kinds of nodes: the company, MSU units, MSU staff, and contacts. 
The arrows between the nodes point in the direction of the relationship. The breadth-first layout places the company at the base and the connected people and staff below it, with the MSU units above it. 
The user can scroll to zoom and click and drag to move around. Clicking a node highlights it and lists everything it is connected to in the side panel, with → for outgoing and ← for incoming relationships. Clicking the empty background or "Clear selection" clears it. 
The side panel also shows how many nodes of each type are in the graph, and the Fullscreen and Export PDF buttons. 

Major functions:
- RelationshipGraph({data}): 
    Converts the nodes and edges into Cytoscape elements, applies the styles and layout, and registers the click handlers. It destroys the graph when the page is left. 
- toggleFullscreen(): 
    Enters or exits fullscreen for the graph and side panel. 
- exportPDF(): 
    Saves the whole graph (not just the visible part) as an image and downloads it as relationship_graph.pdf using jsPDF. 
- ResizeObserver (inside useEffect): 
    Resizes and refits the graph when its container changes size when going in or out of fullscreen.

Temporal Graph (Engagement Timeline):
This graph was made by Alvin Zaka, and it is displayed in the company page and the Engagement Timelines page. It displays the college's activity with the company over the years, so staff can see when a partnership is growing or slowing down. 
There is one row for each type of activity the company has: Giving, Research Awards, Talent & Recruiting, Asks, Touchpoints and Tasks, each with a color and a count of the events shown. Events that happen on one day are shown as dots, and events with an end date (research awards) are shown as bars covering their duration. 
A dashed line marks today. 
Hovering over an event shows a tooltip with its type, description, amount and date. If the event is linked to another one (for example an ask that led to a gift), the linked event is circled and connected by a line. 
The From and To dropdowns zoom in on a range of years, and Reset goes back to the full history. By default the range runs from the earliest activity (or the current year if earlier) to the latest activity (or the current year if later). If there is no activity yet, the page shows "No activity history yet."
The Export PDF button saves the timeline as a PDF, and the Export CSV button downloads the company's activities as a spreadsheet. Both buttons are disabled until a company with activity is selected. (On temporal_page.js)

Major functions: 
- dateToX(date, minDate, maxDate, chartLeft, chartRight): 
    Converts a date into a horizontal position on the chart. 
- dotPosition(act): 
    Gets the x and y position of an activity, used to draw the line between linked activities. 
- showTooltip(e, activity): 
    Saves the hovered activity and the mouse position so the tooltip can be displayed. 
- tooltipTitle(activity, meta) / tooltipDescription(activity): 
    Gets the tooltip title (sub type, or the category name) and the description (the notes). 
- formatMonthYear(date): 
    Formats a date like "Mar 2024" for the tooltip. 
- handleFromChange(e) / handleToChange(e): 
    Update the year range. If the chosen year would make the range invalid (From after To, or To before From), the other end moves with it.
- handleChange(e) (temporal_page.js): 
    Saves the company chosen in the dropdown, which loads that company's details and activities. 
- inlineStyles(source, target) (temporal_page.js): 
    Copies the computed styles (fill, stroke, font and so on) from the SVG onto its copy, one element at a time. This is needed because styles from the CSS file are lost when the SVG is converted to an image. 
- exportPDF() (temporal_page.js): 
    Copies the SVG, applies inlineStyles, draws it on a white canvas at twice the size, and saves it as a PDF named "{company name} timeline.pdf" using jsPDF. 
- textFix(value) (temporal_page.js): 
    Prepares a value for the CSV. Empty values become blank, and values containing a comma, quote or new line are wrapped in double quotes so the columns stay correct. 
- exportCSV() (temporal_page.js): 
    Downloads the company's activities as "{company name} activities.csv" with the columns occurred_on, ended_on, activity_type, sub_type, amount, status, and notes. A byte order mark is added at the start so accents and dashes in the notes display correctly in Excel.


Profile Page:
This page is made by Aayush Jagtap, the user can get access to it from the sidebar. 
It shows the signed-in user's account details, their linked staff record, and the companies they follow. The follow button on company pages and the Following list in the sidebar use the same follows. 
Follows are stored by the company's source record instead of its internal ID, so they survive a reseed and still point to the right company after a merge. 

Major functions: 
- get_profile(): 
    Gets the signed-in user's email, name, role and linked staff person. 
- list_follows(): 
    Gets the companies the user follows, showing each merged company once. 
- follow_company(): 
    Follows a company using its source record. 
- unfollow_company(company_id): 
    Removes every follow that now points to the same merged company.

Resend instructions: 
The website uses Resend for the email sending system that sends users email such as account activated comfirmation, reset password. For the future, can also add a feature that when an account was deleted and it will send the user a message such as, "Your account has been removed from the MSU Engineering Engagement Hub". Although I Zhixiang Miao finished a basic template of that feature, but it can only send the email to the same user who signed into the Resend. 
To make it fully work and send email to any user, do the following:
1. Own a domain for the website. 
2. Add the domain into the Resend. 
3. Copy the DNS (Domain Names System) record the Resend provides into the domain provider's website (Paste the record under something like Manage DNS of the provider's website). 
4. Go back to Resend, go to the domains, select the domain just added and verify. 
5. Replace the testing email address of the Resend, which is onboarding@resend.dev in "backend/email_sender" (leave <> unchanged) with the address of the owned domain. 
6. Test and make sure the email sender works. 


## Roadmap
Add new users by admins:
- Add a page in account management page that the admin can manually sign up an account for the new user who needs to access the website, after successfully signed up an account for the new user and assigned the role, an notification email should be sent into the email address that was used for sign up. Then the account can only be activated after the added user verified using the link provided in the email. 


## Authors and acknowledgment
Emmanuel Koshy
Zhixiang Miao
Aayush Jagtap
Alvin Zaka

## Sponsor acknowledgment
Bob Irland
Mike Wallace


