SMART PHARMACY - د پیلولو لارښود

دا پروژه د HTML, CSS, JavaScript, FastAPI او SQLite په وسیله جوړه شوې.

۱) په کمپیوټر کې Python نصب کړه.
۲) د پروژې فولډر خلاص کړه.
۳) Terminal / CMD کې دا امرونه اجرا کړه:

   python -m venv venv

   Windows:
   venv\Scripts\activate

   Android/Termux یا Linux:
   source venv/bin/activate

   pip install -r requirements.txt
   uvicorn app.main:app --reload

۴) په براوزر کې دا پته خلاصه کړه:
   http://127.0.0.1:8000

۵) د API د ازموینې لپاره:
   http://127.0.0.1:8000/docs

د مدیر (Admin) حساب:
لومړی عادي حساب جوړ کړه، بیا د SQLite ډیټابېس کې د هماغه کارن role له customer څخه admin ته بدل کړه.

د SQL امر:
UPDATE users SET role='admin' WHERE email='ستاسې-ایمیل';

مهم:
- د لومړي ځل لپاره د درملو څو نمونې په اتومات ډول اضافه کېږي.
- د مشتری فرمایشونه pending حالت کې وي؛ درملتون باید یې تایید کړي.
- د نسخې لرونکي درمل باید د مسلکي درمل جوړونکي/فارمسست له تایید پرته ونه سپارل شي.
- دا د پیل نسخه ده؛ د واقعي کاروبار لپاره HTTPS، backup، قوي admin setup، د پیسو خوندي سیستم او د محلي قوانینو رعایت ضروري دي.

که د موبایل له لارې کار کوې، Termux نصب او Python setup ته اړتیا لرې. په عادي موبایل براوزر کې یوازې د index.html پرانیستل کافي نه دي، ځکه FastAPI سرور باید روان وي.
