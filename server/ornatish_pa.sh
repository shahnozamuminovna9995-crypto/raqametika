#!/bin/bash
# RaqamEtika – PythonAnywhere'ga o'rnatish / yangilash.
# Ishlatish (PythonAnywhere -> Consoles -> Bash):
#   bash ~/raqametika/server/ornatish_pa.sh
set -e
PY="${PY:-python3.12}"
REPO="$HOME/raqametika"
SRV="$REPO/server"
DATA="$HOME/raqametika_data"
WSGI="/var/www/${USER,,}_pythonanywhere_com_wsgi.py"

echo "== 1/4 Kod yangilanmoqda =="
cd "$REPO" && git pull --ff-only || true

echo "== 2/4 Kutubxonalar o'rnatilmoqda ($PY) =="
$PY -m pip install --user --quiet --upgrade -r "$SRV/requirements.txt"

echo "== 3/4 Baza tayyorlanmoqda =="
mkdir -p "$DATA"
if [ ! -f "$DATA/raqametika.db" ]; then
  PAROL="Re$(tr -dc 'A-Za-z0-9' </dev/urandom | head -c 10)7"
  RAQAMETIKA_DATA="$DATA" RAQAMETIKA_AUTO_DEMO=0 RAQAMETIKA_ADMIN_PASSWORD="$PAROL" \
    $PY -c "import sys; sys.path.insert(0, '$SRV'); from app.main import _startup; _startup()"
  echo "login: admin   parol: $PAROL" > "$DATA/admin_parol.txt"
  chmod 600 "$DATA/admin_parol.txt"
  echo "Administrator hisobi yaratildi."
else
  echo "Baza mavjud – ma'lumotlar saqlanib qoldi."
fi
# ikki super administrator: rektor va rektor yordamchisi (bir marta yaratiladi)
RAQAMETIKA_DATA="$DATA" RAQAMETIKA_AUTO_DEMO=0 $PY "$SRV/superadminlar.py"

echo "== 4/4 Veb-ilova ulanmoqda =="
if [ ! -f "$WSGI" ]; then
  echo "XATO: $WSGI topilmadi."
  echo "Avval Web bo'limida 'Add a new web app' -> 'Manual configuration' -> 'Python 3.12' ni bosing, keyin shu buyruqni qayta ishga tushiring."
  exit 1
fi
cat > "$WSGI" <<PYEOF
# RaqamEtika (avtomatik yozilgan)
import sys
sys.path.insert(0, "$SRV")
from wsgi import application  # noqa
PYEOF
touch "$WSGI"

echo
echo "==============================================="
echo " TAYYOR!  Sayt manzili:  https://${USER,,}.pythonanywhere.com"
cat "$DATA/admin_parol.txt"
echo " Kirgach parolni darhol almashtiring (yuqoridagi 'Parol' tugmasi)."
echo "==============================================="
