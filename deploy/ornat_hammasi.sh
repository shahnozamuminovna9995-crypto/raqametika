#!/bin/bash
# RaqamEtika: barcha tayyor modullarni jonli serverga bir yo'la o'rnatish (PythonAnywhere Bash konsolida).
#   bash ~/ornat_hammasi.sh
# Tartib: to'liq zaxira -> Telegram bot -> Super admin -> Kontrakt -> Kutubxona -> Akademik -> "dissertatsiya" so'zini olish.
# Har bir modul o'z zaxirasini oladi va import xato bo'lsa o'zini qaytaradi; bittasi xato bersa skript to'xtaydi.
set -u
cd ~
R=https://raw.githubusercontent.com/shahnozamuminovna9995-crypto/raqametika
STAMP=$(date +%m%d_%H%M)
echo "== 0. To'liq zaxira: ~/zaxira_$STAMP"
mkdir -p ~/zaxira_$STAMP && cp -a ~/raqametika_app/app ~/zaxira_$STAMP/app || exit 1
python3.12 -c "import sqlite3,os;s=sqlite3.connect(os.path.expanduser('~/raqametika_data/raqametika.db'));d=sqlite3.connect(os.path.expanduser('~/zaxira_$STAMP/raqametika.db'));s.backup(d);print('baza zaxiralandi')" || exit 1
run() {  # nom sha versiya
  echo; echo "== $1 ($2)"
  curl -fsSL -o ~/ornat_$1.py $R/$2/deploy/ornat_$1.py || { echo "YUKLAB BO'LMADI: $1"; exit 1; }
  python3.12 ~/ornat_$1.py $2 $3 || { echo "TO'XTADI: $1 o'rnatilmadi (o'zi qaytarildi). Oldingilari ishlayapti."; exit 1; }
}
run telegram   0e933dfc02cd28dbe7af0c4f0032b0fb98456cb7 1216tg
run superadmin ca0b6f9f43302d9d357b65122583e06d131fcb3f 1216sa
run kontrakt   fae8957603eb2c799f2bb7a8c54f264a7363d4da 1216kt
run kutubxona  68e8ef91c8d80154bbf734921faba150e9fa514c 1216kb
run akademik   8319665e471a59034f4a1f38250d7a651f3f7c41 1216ak
echo; echo "== dissertatsiya so'zini olish"
curl -fsSL -o ~/diss_sozini_ol.py $R/d2d59d8ecda01d17b960866c14a573ec66320f85/deploy/diss_sozini_ol.py && python3.12 ~/diss_sozini_ol.py | tail -25
echo; echo "== Yakuniy tekshiruv"
cd ~/raqametika_app && python3.12 -c "import app.main as m; P=[getattr(x,'path','') for x in m.app.routes]; print('import OK, yo\'llar:', len(P)); [print(' ',k, sum(1 for p in P if k in p)) for k in ('telegram','/api/sa/','kontrakt','kutubxona','akademik')]"
touch /var/www/raqametikanavoiy_pythonanywhere_com_wsgi.py
echo "HAMMASI TAYYOR. Qaytarish kerak bo'lsa: cp -a ~/zaxira_$STAMP/app/. ~/raqametika_app/app/ && touch /var/www/*_wsgi.py"
