#!/bin/bash
# Saytni DEMO rejimga o'tkazish: demo hisoblar (admin/Admin2026, rahbar/Rahbar2026, oqituvchi/Oqituvchi2026,
# talaba/Talaba2026) va sintetik ma'lumotlar. Haqiqiy baza (~/raqametika_data) o'zgarmaydi.
# Ishlatish:  bash ~/raqametika/server/demo_rejim.sh
mkdir -p "$HOME/raqametika_data"
touch "$HOME/raqametika_data/DEMO_REJIM"
cd "$HOME/raqametika" && git pull --ff-only || true
touch /var/www/${USER,,}_pythonanywhere_com_wsgi.py
echo "DEMO rejim yoqildi: https://${USER,,}.pythonanywhere.com"
echo "Demo hisoblar: admin/Admin2026  rahbar/Rahbar2026  oqituvchi/Oqituvchi2026  talaba/Talaba2026"
echo "Haqiqiy rejimga qaytish: bash ~/raqametika/server/haqiqiy_rejim.sh"
