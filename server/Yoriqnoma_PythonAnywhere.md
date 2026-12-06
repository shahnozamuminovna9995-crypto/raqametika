# RaqamEtika’ni internetga chiqarish (PythonAnywhere, bepul)

Natija: `https://LOGININGIZ.pythonanywhere.com` – hamma bir xil bazadan foydalanadi,
talaba va o‘qituvchilar o‘zi ro‘yxatdan o‘tadi, siz (admin) tasdiqlaysiz.

## 1. Hisob ochish (5 daqiqa)
1. https://www.pythonanywhere.com/registration/register/beginner/ ga kiring.
2. Username (bu sayt manzili bo‘ladi, masalan `raqametika`), e-mail, parolni yozing, shartlarni o‘qib belgilang → **Register**.
3. E-mailga kelgan xatdagi havolani bosib tasdiqlang.

## 2. Veb-ilova yaratish
1. Yuqoridagi menyudan **Web** → **Add a new web app** → **Next**.
2. **Manual configuration** ni tanlang (Flask/Django emas!).
3. **Python 3.12** → **Next**. Ilova yaratiladi.

## 3. Dasturni o‘rnatish (bitta buyruq)
1. Menyudan **Consoles** → **Bash** ni bosing (qora oyna ochiladi).
2. Quyidagi ikki qatorni nusxalab qo‘ying va **Enter** bosing:

```
git clone https://github.com/shahnozamuminovna9995-crypto/raqametika.git
bash raqametika/server/ornatish_pa.sh
```

3. 1–2 daqiqadan so‘ng **TAYYOR!** yozuvi, sayt manzili va admin paroli chiqadi. Parolni yozib oling
   (u `~/raqametika_data/admin_parol.txt` faylida ham saqlanadi).

## 4. Ishga tushirish
1. **Web** bo‘limiga qayting → yashil **Reload** tugmasini bosing.
2. Shu sahifadagi **Force HTTPS** ni yoqing (xavfsiz ulanish).
3. Saytni oching: `https://LOGININGIZ.pythonanywhere.com`, `admin` va berilgan parol bilan kiring,
   darhol parolni almashtiring.

## 5. Birinchi sozlash (admin)
1. **Sozlamalar** – muassasa nomi (PROFI UNIVERSITY), vaznlar.
2. **Ma’lumot importi** yoki **Guruhlar** – guruhlarni kiriting (talabalar ro‘yxatdan o‘tishda guruhni shu ro‘yxatdan tanlaydi).
3. **O‘lchov davrlari** – birinchi davrni yarating.
4. Havolani talaba va o‘qituvchilarga yuboring. Ular **Ro‘yxatdan o‘tish** orqali ariza beradi,
   siz **Foydalanuvchilar** sahifasida **Tasdiqlash** ni bosasiz. Kerak bo‘lmasa ro‘yxatni **Yopish** mumkin.

## Muhim
- Bepul hisobdagi sayt **har oy** uzaytirilishi kerak (2026-yildan beri muddat 1 oy): **Web** bo‘limiga kirib muddatni uzaytirish tugmasini (“Run until … from today”) bosing. PythonAnywhere oldindan e-mail yuboradi. Doimiy ishlashi uchun pullik Developer tarifi kerak.
- Bepul hisobda 512 MB joy va 1 ta veb-ilova bor – dissertatsiya tajribasi uchun yetarli.
- Yangilash: Bash’da `bash ~/raqametika/server/ornatish_pa.sh`, keyin **Reload**. Ma’lumotlar saqlanib qoladi.
- Zaxira nusxa: **Files** bo‘limida `raqametika_data/raqametika.db` faylini yuklab oling.
- Haqiqiy talabalar ma’lumoti kiritilishidan oldin rozilik matni va universitet tartibini tekshiring.
