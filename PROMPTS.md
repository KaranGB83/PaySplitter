## PROMPT 1 Claude

I want you to read the entire document, after reading you will understand that we have to create app which will split the expenses between people. We are going to use Django for the backend and React for the frontend and Postgres for the database we are using gemini ai studio for the LLM provider here are the details which I can share with you: 
my aistudo api key: kkk

name: PaySplitter

project name: PaySplitter.
Also our Djano project name is going to be PaySplitter for the GitHub too.
For the backend it should have Django apps: one for account management So user can create accounts and use the app(login, register and logout required), one app for the expense management so user can track their expense and core logic split expense should be here , one app for messenger where user can chat and create groups, one app for ai bot which will use ai to parse the natural text and split the expense.

In models.py should have created_at and updated_at column for every table also we can create schema.py if needed to create schemas ,we need one util file which will have all the utility functions for the app, using those models we need to create dao.py which will have CRUD operation functions which we need to use more than one time for the project. Now create views.py make sure that all the functions have proper decorates on them such as login_required, once the views are complete create controller.py which will have functions with cases to control the API according to request method. after that it should have urls.py with proper endpoints to use for the frontend and use JWT for the auth if needed. Make sure every endpoints returns the proper JsonResponse based on the api.

For the frontend  it should have template and static folder for every app also it should have one single folder of the app and then the files  such as templates and .js files (follow my  kbfinance file structure for the frontend:https://github.com/KaranGB83/kbFinance) ,  try to make reusable components so code will be compact, use bootstrap for better UI, lets not use more than one styles.css file in each app try to use css inside react app, every fetch request should have needed headers such as CSRF_TOKEN and JWT if needed.  use AJAX so UI don't face the concurrency problems, Try to use react SPA so we don't have write extra html. It should be responsive on both desktop and mobile. 

make sure the README.md have the structure and setup of the application lets leave the other .md files empty for now.

from the bonus try to implement: Dark mode toggle and proper mobile responsive design — this is a customer-facing app,
polish matters, Export group ledger as CSV or PDF,

Take time to understand the structure and make sure that code is error free it should have readability and single line comments and multiline docstring inside functions/classes so user can understand what that function or class is doing. Make sure that every required functions are implemented

also I am using ubuntu so give me once you done creating the project give some cmd to setup and create the app(sush as touch and djando-admin)

## PROMPT 2 claude

my current project: https://github.com/KaranGB83/PaySplitter my previous chat:https://claude.ai/chat/613c88ed-4840-4cbf-b40a-ce18f063e53f?onboarding=1 this is the cmd I use but limit is over with only completing backend and database setup:[PROMPT ]

Now give me frontened files needed for this so my app will be ready to run locally. make sure that to keep this simple so it can be done in one claude session. You should only create .html files in templates folder and .js with react files in static the way I have done in kbfinance. It doesn't have to be extraordinary but they should meet requirements said it in document and keep them simple so they will be managable 

## PROMPT 3 copilot

Fix the errors in all the templates and make my project running

## PROMPT 4 copilot

The Error is still there fix it 

## PROMPT 5 copilot 
If you want rewrite the all the templates according to backend
read /home/karangb/projects/unicoI/PaySplitter/Unico_Connect_SWE_Intern_May2026.pdf and make sure everything required is done and also it should run without errors

## PROMPT 6 claude

https://github.com/KaranGB83/PaySplitter

its showing no groups when clicked on ai parse and chat
