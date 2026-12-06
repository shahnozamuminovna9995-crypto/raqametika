#!/bin/bash
# Saytni HAQIQIY rejimga qaytarish (o'z ro'yxatdan o'tgan foydalanuvchilar, haqiqiy baza).
rm -f "$HOME/raqametika_data/DEMO_REJIM"
touch /var/www/${USER,,}_pythonanywhere_com_wsgi.py
echo "Haqiqiy rejim yoqildi: https://${USER,,}.pythonanywhere.com"
