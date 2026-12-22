# NormaMonitor

Norma-huquqiy hujjatlar (NHH) va ularning loyihalarini kuzatib, biznes va davlat xodimlari uchun tushunarli xulosa beradigan platforma.

- **Backend:** Python, FastAPI, PostgreSQL.
- **AI qismi:** Claude. Hujjatni sohaga ajratadi, "xulosa namunalari v2" bo'yicha batafsil va qisqa xulosa yozadi, skan PDF'ni o'qiydi va savollarga manba ko'rsatib javob beradi.
- **Frontend:** Next.js. Unda ochiq sayt, foydalanuvchi kabineti va muharrir paneli bor. Dizayn prototip 3.0 dagi «Ҳошия» tizimiga asoslangan: Source Serif + Golos Text shriftlari, hoshiyali hujjat varag'i, loyiha uzuq sariq chiziq va qabul qilingan hujjat yaxlit yashil chiziq bilan belgilanadi. Yorug', qorong'i va tizim mavzulari bor.

Telegram bot keyingi bosqichda shu API ustiga quriladi.

## Demo (GitHub Pages)

Ochiq saytning statik demo versiyasi: https://mrakramov.github.io/norma-monitor/

Demoda 20 ta real hujjat bo'yicha qisqa va batafsil xulosalar hamda qidiruv ishlaydi. Server, baza va Claude esa ishlamaydi, shuning uchun kabinet, savol-javob va muharrir paneli o'rnida izoh chiqadi.

Demo `.github/workflows/pages.yml` orqali har push'da va har kuni qayta quriladi. Lokal yig'ish:

```bash
cd backend && python -m app.cli export-demo ../frontend/public/demo
cd ../frontend && NEXT_PUBLIC_DEMO=1 NEXT_PUBLIC_BASE_PATH=/norma-monitor npm run build   # natija: out/
```

## Telegram bot va Mini App

Botning asosiy interfeysi Mini App: Telegram ichida ochiladigan ilova (`/tg`). Unda to'rtta bo'lim bor: soha bo'yicha lenta, barcha xulosalar, savol-javob va soha tanlash.

- **Kirish.** Mini App ochilganda Telegram yuborgan `initData` backend'da bot tokeni bilan tekshiriladi (`POST /api/auth/telegram`). Har bir Telegram foydalanuvchisiga bitta hisob ochiladi, parol kerak emas.
- **Mavzu.** Ilova Telegram'ning yorug' yoki qorong'i mavzusiga o'zi moslashadi.
- **Havolalar.** `t.me/<bot>?startapp=doc_12` havolasi Mini App'ni to'g'ridan-to'g'ri 12-hujjatda ochadi.
- **Bot buyruqlari:**
  - `/start` — Mini App tugmasini beradi;
  - `/yangi` — so'nggi xulosalar;
  - `/obuna` — xabarnomalarni yoqish yoki o'chirish.

  Oddiy matn yozilsa, savol sifatida qabul qilinadi va javob manbalar bilan qaytadi.
- **Xabarnoma.** Muharrir xulosani tasdiqlaganda shu sohani tanlagan foydalanuvchilarga xabar boradi. Kanal sozlangan bo'lsa, Telegram posti kanalga ham chiqadi.

### Sozlash

1. @BotFather → `/newbot` → olingan tokenni `.env` dagi `TELEGRAM_BOT_TOKEN` ga, bot nomini `TELEGRAM_BOT_USERNAME` ga yozing.
2. @BotFather → `/mybots` → bot → **Bot Settings → Configure Mini App → Enable Mini App** → manzilni kiriting:
   - hozircha demo: `https://mrakramov.github.io/norma-monitor/tg/` (20 ta real xulosa, kirishsiz);
   - server tayyor bo'lganda: `https://<domen>/tg`.
3. `.env` dagi `TELEGRAM_WEBAPP_URL` ga ham shu manzilni yozing.
4. Botni ishga tushiring: `cd backend && python -m app.telegram.bot`. Bot polling rejimida ishlaydi, shuning uchun ochiq server shart emas. Docker'da u `bot` servisi sifatida ishlaydi.
5. Ixtiyoriy: botni kanalga admin qiling va `TELEGRAM_CHANNEL_ID` ni yozing.

Mini App'ni oddiy brauzerda ham ochish mumkin (`http://localhost:3000/tg`). Bunda u ochiq ma'lumotlar bilan ishlaydi, sinash uchun qulay.

## Qanday ishlaydi

```
lex.uz / regulation.adliya.uz / qo'lda yuklash (matn yoki PDF)
        │
        ▼
 yig'uvchi ──► OCR (skan bo'lsa, Claude) ──► modda/band bo'yicha bo'laklash ──► qidiruv indeksi
        │
        ▼
 Claude Haiku: soha va metama'lumot ──► Claude Sonnet: batafsil xulosa ──► qisqa xulosa (Telegram)
        │
        ▼
 avtomatik tekshiruv (namuna qoidalari) ──► muharrir navbati ──► tasdiqlangach saytda
```

**Muhim qoida:** AI yozgan har bir xulosa avval muharrir (yurist) navbatiga tushadi. Tasdiqlanmaguncha o'quvchilarga ko'rinmaydi.

### AI agent qanday "o'rganadi"

Model qayta o'qitilmaydi (fine-tune qilinmaydi). Sifat to'rt yo'l bilan oshiriladi:

1. **Bilim bazasi har kuni yangilanadi.** Yig'uvchi yangi hujjatlarni oladi, agent faqat shu bazadan javob beradi.
2. **Namuna qoidalari koddagi tekshiruvga aylangan.** Ular `backend/app/ai/validate.py` faylida: 1 000 belgi, 20 so'zli gap, 480 belgili abzats, band raqamiga tayanish, loyiha va qabul qilingan hujjat tili. Qoidani buzgan qoralamani Claude bir marta o'zi tuzatadi.
3. **Muharrir tuzatishlari saqlanadi.** Ular `review_events` jadvaliga yoziladi. Takrorlanuvchi xatolar `backend/app/ai/prompts.py` dagi yangi qoidaga aylanadi.
4. **Baholash to'plami bor.** `backend/eval/questions.json` faylidagi "savol → to'g'ri hujjat" juftliklari bo'yicha sinov `python -m app.cli eval` buyrug'i bilan ishga tushadi. Prompt yoki model o'zgarsa, avval shu yerda tekshiriladi. CI har push'da 90% dan pastga tushmasligini tekshiradi.

### Davlat xodimining savoli qanday ishlaydi

`POST /api/ask` quyidagi tartibda ishlaydi:

1. Claude Haiku savoldan qidiruv rejasini tuzadi: kalit so'zlar, qabul qilingan hujjatmi yoki loyiha, vaqt oralig'i, soha.
2. PostgreSQL to'liq matnli qidiruvi foydalanuvchi tanlagan sohalarda eng yangi hujjatlarni topadi.
3. Claude faqat topilgan bo'laklar asosida javob yozadi va har bir da'voga `[1]`, `[2]` ko'rinishida manba qo'yadi.

Hech narsa topilmasa, agent "topilmadi" deydi va modelga javob uchun so'rov yubormaydi.

Kirill va lotin yozuvi bir-biriga mos keladi: "Солиқ" va "soliq" bir xil topiladi.

## Tuzilma

```
backend/
  app/
    ai/            Claude: llm.py (API), prompts.py, templates.py (4 namuna), validate.py,
                   classify.py, summarize.py, answer.py (agent), ocr.py, evaluate.py
    api/           auth.py, documents.py (sayt, lenta, qidiruv, /ask), admin.py (muharrir)
    collectors/    lexuz.py, regulation.py
    services/      ingest.py, pipeline.py, search.py, summaries.py
    text/          translit.py (kirill↔lotin), chunker.py (modda/band), extract.py (HTML/PDF)
    seed/          12 soha va prototip 3.0 dagi 20 ta real xulosa
    cli.py         seed | create-admin | collect | process | eval
  alembic/         baza migratsiyalari
  tests/           pytest (Claude soxta mijoz bilan almashtiriladi)
  eval/            baholash to'plami
frontend/
  app/             / (sayt), /hujjat/[id], /kirish, /royxat, /kabinet, /kabinet/sohalar,
                   /admin, /admin/yangi, /admin/xulosa/[id]
  components/, lib/
docker-compose.yml  db + api + worker + web
```

## Ishga tushirish

### Docker bilan (eng oson)

```bash
cp .env.example .env          # ANTHROPIC_API_KEY va JWT_SECRET ni yozing
docker compose up --build
docker compose exec api python -m app.cli seed
docker compose exec api python -m app.cli create-admin admin@example.uz 'KuchliParol123'
```

Sayt: http://localhost:3000, API hujjatlari: http://localhost:8000/docs.

### Docker'siz (dasturlash uchun)

PostgreSQL 16 kerak.

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp ../.env.example .env        # DATABASE_URL va ANTHROPIC_API_KEY
alembic upgrade head
python -m app.cli seed
python -m app.cli create-admin admin@example.uz 'KuchliParol123'
uvicorn app.main:app --reload --port 8000

# Frontend (boshqa terminalda)
cd frontend
npm install
npm run dev                    # http://localhost:3000, /api ni backend'ga uzatadi
```

Birinchi ro'yxatdan o'tgan foydalanuvchi avtomatik ravishda administrator bo'ladi.

### Testlar

```bash
cd backend
createdb norma_test            # bir marta
pytest -q                      # Claude API chaqirilmaydi
python -m app.cli eval --retrieval-only
```

## Rollar va tariflar

| Rol / tarif | Nima ochiq |
|---|---|
| Mehmon | Qisqa xulosalar, qidiruv |
| Bepul (FREE) | Kabinet, 1 ta soha bo'yicha lenta, kuniga 5 ta savol |
| Professional (PRO) | Batafsil xulosa, 3 ta soha, kuniga 100 ta savol, chuqur tahlil (Sonnet) |
| Korporativ | 12 ta soha, kuniga 500 ta savol |
| Muharrir (EDITOR) | Ko'rik navbati, tahrirlash, tasdiqlash, hujjat qo'shish |
| Administrator | Muharrir huquqlari + foydalanuvchi roli va tarifini o'zgartirish |

To'lov (Click/Payme) hali ulanmagan. Tarifni administrator `PUT /api/admin/users/{id}` orqali beradi.

## Muhim eslatmalar

- **Yig'uvchilar jonli saytda tekshirilmagan.** Kod lex.uz va regulation.adliya.uz sahifalarining ochiq ko'rinadigan tuzilmasi bo'yicha yozilgan. Production'dan oldin selektorlarni tekshiring va `.env` dagi `LEX_DISCOVERY_URLS`, `REGULATION_DISCOVERY_URLS` ni to'ldiring. Ungacha hujjatlarni muharrir panelidagi "Hujjat qo'shish" orqali yuklang.
- **Seed ma'lumotlari** prototip 3.0 dan olingan 20 ta xulosa. Ular namuna v2 qabul qilinishidan oldin yozilgan va yurist ko'rigidan o'tmagan, shuning uchun tekshiruvchi ularda xatolarni ko'rsatadi (masalan, sarlavha 90 belgidan uzun). Muharrir ularni panelda tuzatishi mumkin.
- **Narx.** Xulosa yozishda Sonnet, tasnif va savol-javobda Haiku ishlatiladi. Uzun shablon qoidalari prompt keshi bilan yuboriladi. Hisob-kitob "NormaMonitor: ishlab chiqish rejasi" hujjatida.
- **Maxfiylik.** Savollar Claude API'ga yuboriladi. Davlat tashkilotlari bilan ishlashdan oldin buni yuristlar bilan kelishing.

## Keyingi qadamlar

1. Telegram bot (aiogram): soha tanlash, ogohlantirish, savol berish, kanalga avtomatik post.
2. Yig'uvchilarni jonli saytda sozlash; Adliya vazirligidan rasmiy ma'lumot almashinuvini so'rash.
3. Click/Payme to'lovi va obuna muddatlari.
4. Ko'p hujjatni Batch API orqali arzonroq qayta ishlash; kerak bo'lsa pgvector bilan ma'no bo'yicha qidiruv.
