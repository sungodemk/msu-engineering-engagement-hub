# msu-engineering-engagement-hub

## Name
Michigan State University Engineering Engagement Hub 

## Description
Let people know what your project can do specifically. Provide context and add a link to any reference visitors might be unfamiliar with. A list of Features or a Background subsection can also be added here. If there are alternatives to your project, this is a good place to list differentiating factors.


## Visuals
Depending on what you are making, it can be a good idea to include screenshots or even a video (you'll frequently see GIFs rather than actual videos). Tools like ttygif can help, but check out Asciinema for a more sophisticated method.

## Installation
Within a particular ecosystem, there may be a common way of installing things, such as using Yarn, NuGet, or Homebrew. However, consider the possibility that whoever is reading your README is a novice and would like more guidance. Listing specific steps helps remove ambiguity and gets people to using your project as quickly as possible. If it only runs in a specific context like a particular programming language version or operating system or has dependencies that have to be installed manually, also add a Requirements subsection.

## Usage
Use examples liberally, and show the expected output if you can. It's helpful to have inline the smallest example of usage that you can demonstrate, while providing links to more sophisticated examples if they are too long to reasonably include in the README.

## Technical Guide

Persons:

Company:
This page is made by Zhixiang Miao, the user can get access any company page through portfolio page. 
Inside the company page, the user can see details of the company like its location, owner, industrial details. 
The user can also access the activities, tasks for MSU and their assignees, research awards, capstone teams, contact persons, and the graphs the user can use to visualize the activities throughout years with the company and the relationships with the company. 

Fixtures and major functions: 
Company fixtures loads important fixtures for the company page: 
- Contact dates which also includes the latest contact date. 
- inbounds. 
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
            




Stewardship Que:

Portfolio:

Graphs (Relationship/Temporal):

Dashboard:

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
If you have ideas for features not yet implemented.(i.e. MCP...)

Add new users by admins:
- Add a page in account management page that the admin can manually sign up an account for the new user who needs to access the website, after successfully signed up an account for the new user and assigned the role, an notification email should be sent into the email address that was used for sign up. Then the account can only be activated after the added user verified using the link provided in the email. 


## Authors and acknowledgment
Emmanuel Koshy
Zhixiang Miao
...
...

## Sponsor acknowledgment
Bob ...
Mike ...
Dean ... 

## License
For open source projects, say how it is licensed.

