# RaqamEtika – raqamli etika tahliliy platformasi

PROFI UNIVERSITY · magistrlik dissertatsiyasi dasturiy ishlanmasi.

Platforma brauzerda to‘liq ishlaydi (Python kodi Pyodide orqali), internetsiz ham ochiladi va telefonga ilova sifatida o‘rnatiladi.

Demo hisoblar (sintetik ma’lumotlar): `rahbar / Rahbar2026`, `oqituvchi / Oqituvchi2026`, `talaba / Talaba2026`, `admin / Admin2026`.

## Haqiqiy versiya (umumiy baza + ro‘yxatdan o‘tish)

`server/` papkasida PythonAnywhere uchun server versiyasi bor: bitta umumiy baza, talaba va o‘qituvchilar
o‘zi ro‘yxatdan o‘tadi, administrator tasdiqlaydi. O‘rnatish: `server/README.md`.

## Fan testlari

Rahbariyat savollar bankini yuklaydi (Excel/CSV, Word/TXT HEMIS formati yoki qo‘lda), har bir talabaga bankdan
tasodifiy savollar beriladi (masalan, 250 tadan 25 ta), platforma javoblarni avtomatik tekshiradi va 5 ballik baho qo‘yadi.
O‘qituvchi o‘z guruhlari natijalarini, rahbariyat guruhlar bo‘yicha umumlashgan natijalar va savollar tahlilini ko‘radi.
