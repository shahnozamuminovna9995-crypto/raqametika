# RaqamEtika – server versiyasi (umumiy baza, ro‘yxatdan o‘tish bilan)

Bu papka PythonAnywhere’da ishlaydigan haqiqiy versiya: barcha foydalanuvchilar bitta bazada,
talaba va o‘qituvchilar o‘zi ro‘yxatdan o‘tadi, administrator tasdiqlaydi.

O‘rnatish (PythonAnywhere → Consoles → Bash):

    git clone https://github.com/shahnozamuminovna9995-crypto/raqametika.git
    bash raqametika/server/ornatish_pa.sh

Yangilash: `bash ~/raqametika/server/ornatish_pa.sh` (ma’lumotlar saqlanib qoladi).
Baza: `~/raqametika_data/raqametika.db`. Admin paroli: `~/raqametika_data/admin_parol.txt`.

## Yangi imkoniyatlar (2026-12-06)

- **Super adminlar:** o‘rnatish skripti `rektor` va `rektor_yordamchisi` hisoblarini yaratadi (administrator roli).
  Parollari `~/raqametika_data/admin_parol.txt` faylida.
- **Talabalar ro‘yxati** (rahbariyat va admin, menyu «Talabalar ro‘yxati»):
  - HEMIS → Talabalar → Excel faylini yuklash, yoki
  - **Google Sheets’dan olish:** havolani kiriting, jadval faqat O‘QILADI (unga hech narsa yozilmaydi).
    «Ro‘yxat havolasi» ustunidagi koordinator jadvallari ham o‘qiladi. Olinadigan ustunlar: Talaba ID, F.I.Sh., Guruh.
    Telefon, Telegram ID kabi ustunlar o‘qilmaydi. «508» filtri – Navoiy filiali talabalari (HEMIS ro‘yxatidagilar har doim olinadi).
    Jadval «Havolaga ega har kim – ko‘ruvchi» qilib ulashilgan bo‘lishi kerak. «Yangilash» tugmasi saqlangan havolani qayta o‘qiydi.
  - Talaba ID psevdonimga aylantiriladi; ro‘yxat yuklangach, talaba ro‘yxatdan o‘tishda faqat o‘z ID’sini kiritadi.
- **Fan testlari:** natijalar (Excel/CSV), guruh bo‘yicha qaydnoma (test oluvchi, fan o‘qituvchisi, kafedra mudiri
  va har bir talaba uchun imzo joyi; chop etish/PDF va Excel), o‘qituvchi faqat o‘z testlarini ko‘radi,
  admin uchun statistika va o‘qituvchilar faolligi.

## Demo rejim
- Demo rejimga o‘tish: `bash ~/raqametika/server/demo_rejim.sh` – demo hisoblar (admin/Admin2026, rahbar/Rahbar2026,
  oqituvchi/Oqituvchi2026, talaba/Talaba2026) va sintetik ma’lumotlar. Haqiqiy baza o‘zgarmaydi (demo baza: `~/raqametika_demo`).
- Haqiqiy rejimga qaytish: `bash ~/raqametika/server/haqiqiy_rejim.sh`.
