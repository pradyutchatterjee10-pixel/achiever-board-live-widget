ACHIEVER TUTORIAL — WBBSE + WBCHSE Board Update Widget

এটি Python Flask-এ তৈরি একটি ছোট responsive widget।

ফাইল:
- app.py: Python backend, board page থেকে notice link পড়ার চেষ্টা করে
- templates/index.html: widget-এর ডিজাইন ও browser-side auto refresh
- requirements.txt: প্রয়োজনীয় Python packages
- Procfile: hosting service-এ run command

গুরুত্বপূর্ণ:
1) Google Sites সরাসরি Python চালায় না। এই app-টি Python সমর্থিত hosting-এ deploy করতে হবে।
2) Deploy হওয়ার পর hosting-এর HTTPS URL Google Sites > Insert > Embed > By URL-এ দিতে হবে।
3) Official board website-এর HTML/structure বদলালে automatic notice extraction কাজ নাও করতে পারে। তাই widget সবসময় official board links দেখায়; গুরুত্বপূর্ণ date/notice official site-এ যাচাই করবেন।
4) এখন parser title/link ভিত্তিক best-effort extraction করে; official API/RSS feed না থাকলে “fully guaranteed live feed” বলা যাবে না।

Local test (Windows CMD):
1. Python install থাকলে folder-এ CMD খুলুন.
2. python -m venv venv
3. venv\Scripts\activate
4. pip install -r requirements.txt
5. python app.py
6. Browser-এ http://127.0.0.1:5000 খুলুন.

Google Sites Embed:
Deploy করার পর hosting থেকে পাওয়া https://... URL কপি করুন.
Google Sites Editor > Insert > Embed > By URL > paste URL > Insert.
Widget-টি Student Banner-এর বাম পাশে resize করুন.
