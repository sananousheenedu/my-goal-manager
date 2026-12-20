# My Goal Manager: Step-by-Step Guide

## 1. Get a Groq key
1. Go to console.groq.com and sign up.
2. API Keys > Create API Key. Copy it and keep it private.

## 2. Test on Google Colab (optional, 20 min)
1. Open colab.research.google.com > New notebook.
2. Click the folder icon and upload app.py, requirements.txt and goal_manager_data.json.
3. Cell 1:
   !pip -q install streamlit groq pandas
4. Cell 2 (tests your key):
   import os, getpass, json
   os.environ["GROQ_API_KEY"] = getpass.getpass("Groq key: ")
   from groq import Groq
   client = Groq(api_key=os.environ["GROQ_API_KEY"])
   r = client.chat.completions.create(model="llama-3.3-70b-versatile", messages=[{"role": "user", "content": 'Return JSON only: {"tasks":[{"title":"...","minutes":30}]} with 3 tasks for the goal Pass math exam.'}], response_format={"type": "json_object"})
   print(json.loads(r.choices[0].message.content))
5. Cell 3 (tests every page):
   from streamlit.testing.v1 import AppTest
   at = AppTest.from_file("app.py", default_timeout=30).run()
   for p in ["Dashboard", "Tasks", "Goals", "Progress", "Time Planner", "AI Coach"]:
       at.sidebar.radio[0].set_value(p).run()
       print(p, "OK" if not at.exception else at.exception)

## 3. Push to GitHub (website, no commands)
1. github.com > New repository > name: my-goal-manager > Public > Create.
2. Click "uploading an existing file".
3. Unzip this folder first, then drag in app.py, requirements.txt, README.md, .gitignore and goal_manager_data.json. (Do not upload the zip itself.)
4. Commit changes. app.py must be at the top level of the repo.

## 4. Deploy the UI on Streamlit
1. Go to share.streamlit.io > Continue with GitHub.
2. Create app > Deploy a public app from GitHub.
3. Repository: your-username/my-goal-manager. Branch: main. Main file: app.py.
4. Advanced settings > Secrets, paste:
   GROQ_API_KEY = "paste_your_key_here"
5. Deploy. Wait 2 to 3 minutes. Your link looks like xxxx.streamlit.app.

## 5. Final check
1. Open the live link. Visit every page and click the AI buttons.
2. Take a screenshot of each page for the README and report.
3. Submit the GitHub link and the Streamlit link.

## Notes
- Never put your Groq key in GitHub. Use Streamlit Secrets only.
- App data resets when Streamlit restarts. The sample data file reloads automatically.
- Open the live app a few minutes before presenting so it is awake.
