"""Ko‘p tillilik (o‘zbek / rus / ingliz): server tomonidan beriladigan mazmun va xato xabarlari.

Asosiy til – o‘zbek (lotin). Rus va ingliz tarjimalari shu yerda saqlanadi.
Til so‘rovdagi «X-Lang» sarlavhasi yoki «lang» parametri orqali tanlanadi.
"""
from __future__ import annotations

LANGS = ("uz", "ru", "en")


def norm_lang(v: str | None) -> str:
    v = (v or "uz").lower()[:2]
    return v if v in LANGS else "uz"


# ------------------------------------------------------------------ tamoyillar
PRINCIPLES = {
    "ru": [("Конфиденциальность и защита данных", "Конфиденциальность"),
           ("Академическая честность", "Академическая честность"),
           ("Ответственное использование ИИ", "Ответственное использование ИИ"),
           ("Культура цифровой коммуникации", "Цифровая коммуникация"),
           ("Цифровое благополучие", "Цифровое благополучие")],
    "en": [("Privacy and data protection", "Privacy"),
           ("Academic integrity", "Academic integrity"),
           ("Responsible use of AI", "Responsible AI use"),
           ("Digital communication culture", "Digital communication"),
           ("Digital well-being", "Digital well-being")],
}

SOURCES = {
    "ru": {"B": "Тест знаний", "S": "Анкета самооценки", "X": "Показатель LMS"},
    "en": {"B": "Knowledge test", "S": "Self-assessment survey", "X": "LMS indicator"},
}

INDICATORS = {
    "ru": {
        "p1_test": ("Тест знаний по конфиденциальности (0–100)", "Определить уровень знания правил защиты персональных данных"),
        "p1_sorov": ("Привычки защиты личных данных (1–5)", "Узнать, как студент оценивает собственное поведение"),
        "p1_lms": ("Использование двухфакторной аутентификации (0–1)", "Наблюдать практику безопасности аккаунта (только да/нет или доля)"),
        "p2_test": ("Тест по правилам цитирования (0–100)", "Определить уровень знания правил академической честности"),
        "p2_sorov": ("Самооценка честности (1–5)", "Определить отношение к честности"),
        "p2_lms": ("Доля работ без превышения нормы заимствований (0–1)", "Обобщённая доля результатов антиплагиата (тексты не анализируются)"),
        "p3_test": ("Тест по политике использования ИИ (0–100)", "Определить знание правил использования ИИ"),
        "p3_sorov": ("Привычка проверять результаты ИИ (1–5)", "Определить критическое отношение к результатам ИИ"),
        "p3_lms": ("Доля работ с указанием участия ИИ (0–1)", "Наблюдать практику прозрачного использования ИИ"),
        "p4_test": ("Тест по сетевому этикету (0–100)", "Определить знание правил онлайн-общения"),
        "p4_sorov": ("Самооценка онлайн-общения (1–5)", "Определить отношение к культуре общения"),
        "p4_qoidabuzarlik": ("Число подтверждённых нарушений правил общения (0–10, обратный)", "Только число официально подтверждённых случаев; тексты переписки не собираются (T3)"),
        "p5_test": ("Тест по цифровой гигиене (0–100)", "Определить знание правил цифрового благополучия"),
        "p5_sorov": ("Самооценка цифровой усталости и экранного времени (1–5)", "Определить благополучие в цифровой среде"),
    },
    "en": {
        "p1_test": ("Privacy knowledge test (0–100)", "Measure knowledge of personal data protection rules"),
        "p1_sorov": ("Personal data protection habits (1–5)", "Learn how the student rates their own behaviour"),
        "p1_lms": ("Use of two-factor authentication (0–1)", "Observe account security practice (yes/no or share only)"),
        "p2_test": ("Citation rules test (0–100)", "Measure knowledge of academic integrity rules"),
        "p2_sorov": ("Integrity self-assessment (1–5)", "Measure attitude towards integrity"),
        "p2_lms": ("Share of works within the similarity threshold (0–1)", "Aggregated share of plagiarism-check results (texts are not analysed)"),
        "p3_test": ("AI policy test (0–100)", "Measure knowledge of AI usage rules"),
        "p3_sorov": ("Habit of verifying AI output (1–5)", "Measure critical attitude to AI output"),
        "p3_lms": ("Share of works disclosing AI use (0–1)", "Observe transparent AI use practice"),
        "p4_test": ("Netiquette test (0–100)", "Measure knowledge of online communication rules"),
        "p4_sorov": ("Online communication self-assessment (1–5)", "Measure attitude to communication culture"),
        "p4_qoidabuzarlik": ("Confirmed communication violations (0–10, reverse)", "Only the number of officially confirmed cases; message texts are not collected (T3)"),
        "p5_test": ("Digital hygiene test (0–100)", "Measure knowledge of digital well-being rules"),
        "p5_sorov": ("Self-assessed digital fatigue and screen time (1–5)", "Measure well-being in the digital environment"),
    },
}

CONSTRAINTS = {
    "ru": [("Чёткость цели", "Для каждого индикатора в интерфейсе указано, зачем он собирается"),
           ("Информированное согласие", "Модуль согласия; согласие можно отозвать в любой момент"),
           ("Минимизация", "Собираются только необходимые индикаторы; тексты переписки не анализируются"),
           ("Анонимизация", "Отчёты для руководства анонимны; группы с n < 10 скрываются"),
           ("Прозрачность", "Студент видит свои показатели и способ их расчёта"),
           ("Человеческий контроль", "Платформа только рекомендует, решение принимает человек"),
           ("Аудит предвзятости", "Проверяются систематические различия между группами"),
           ("Безопасность и подотчётность", "Ролевой доступ, журнал действий, срок хранения")],
    "en": [("Purpose specification", "The interface states why each indicator is collected"),
           ("Informed consent", "Consent module; consent can be withdrawn at any time"),
           ("Data minimisation", "Only necessary indicators are collected; message texts are not analysed"),
           ("Anonymisation", "Management reports are anonymous; groups with n < 10 are hidden"),
           ("Transparency", "Students see their own scores and how they are calculated"),
           ("Human oversight", "The platform only recommends; a person makes the decision"),
           ("Bias audit", "Systematic differences between groups are checked"),
           ("Security and accountability", "Role-based access, audit log, retention period")],
}

CONSENT_TEXT = {
    "ru": ("Я согласен(на), чтобы платформа «RaqamEtika» обрабатывала мои результаты теста знаний по цифровой этике, "
           "анкеты самооценки и обобщённые показатели из LMS (использование 2FA, доля работ без превышения нормы "
           "заимствований, доля работ с указанием участия ИИ, число подтверждённых нарушений правил общения) только "
           "в образовательных целях – для расчёта индекса цифровой этики и получения рекомендаций. Моё имя не "
           "указывается в отчётах; преподаватель и руководство видят только обобщённые результаты групп не менее "
           "чем из 10 студентов. Тексты моей переписки не анализируются. Автоматические дисциплинарные меры по "
           "результатам не применяются. Я могу в любой момент отозвать согласие и потребовать удаления своих данных "
           "(Закон «О персональных данных»)."),
    "en": ("I agree that the RaqamEtika platform may process my digital-ethics knowledge test results, self-assessment "
           "survey answers and aggregated LMS indicators (use of 2FA, share of works within the similarity threshold, "
           "share of works disclosing AI use, number of confirmed communication violations) for educational purposes "
           "only – to calculate the Digital Ethics Index and give me recommendations. My name is not shown in reports; "
           "teachers and management see only aggregated results of groups of at least 10 students. The texts of my "
           "messages are not analysed. No automatic disciplinary measures are taken based on the results. I may withdraw "
           "my consent and request deletion of my data at any time (Law “On Personal Data”)."),
}

# ------------------------------------------------------------------ test (B)
TEST = {
    "ru": {
        1: [("Какой пароль самый надёжный?", ["12345678", "Ваше имя и год рождения", "Уникальный пароль не менее 12 символов из букв, цифр и знаков", "Один сложный пароль для всех сайтов"]),
            ("Зачем нужна двухфакторная аутентификация (2FA)?", ["Чтобы ускорить интернет", "Чтобы защитить аккаунт даже при краже пароля", "Чтобы не запоминать пароль", "Чтобы отключить рекламу"]),
            ("Публикация личной фотографии одногруппника в соцсети без его согласия…", ["Допустима, если фото красивое", "Нарушает правила защиты персональных данных и приватности", "Возможна только в закрытой группе", "Возможна только во время занятий"]),
            ("На почту пришла ссылка «ваш аккаунт заблокирован, введите пароль». Как правильно поступить?", ["Открыть ссылку и ввести пароль", "Переслать письмо одногруппникам", "Не открывая ссылку, проверить через официальный сайт или IT-отдел", "Отправить пароль в ответном письме"])],
        2: [("Нужно ли указывать источник, если вы пересказываете мысль автора своими словами (парафраз)?", ["Нет, ведь слова изменены", "Да, ссылка на автора идеи обязательна", "Только при прямой цитате", "Только для книг"]),
            ("Что считается плагиатом?", ["Цитата в кавычках с указанием источника", "Включение текста из интернета в свою работу без источника", "Самостоятельное изложение своих мыслей", "Консультация с преподавателем"]),
            ("Повторная сдача своей ранее сданной работы в новом курсе без разрешения…", ["Считается самоплагиатом", "Всегда разрешена", "Возможна только на заочном обучении", "Не связана с академической честностью"]),
            ("Если система антиплагиата показала высокий процент совпадений, как правильнее поступить?", ["Обмануть систему, заменив слова синонимами", "Правильно оформить цитаты, указать источники и самостоятельно переработать текст", "Перевести работу на другой язык", "Ничего не делать"])],
        3: [("Что нужно сделать, используя в задании текст, созданный искусственным интеллектом (ИИ)?", ["Сдать как собственную работу", "Следуя правилам дисциплины/вуза, указать участие ИИ", "Переписать текст ИИ, чтобы скрыть его", "Сообщить, только если спросит преподаватель"]),
            ("Как правильно относиться к научным источникам и цифрам, приведённым чат-ботом ИИ?", ["Всегда принимать как верные", "Проверять по первоисточникам, так как ИИ может «выдумывать» данные", "Доверять только ответам на английском", "Вообще не указывать источники"]),
            ("Если ввести в инструмент ИИ личные данные одногруппников (имя, телефон, оценки)…", ["Проблемы нет", "Нарушается конфиденциальность: данные передаются третьей стороне", "Проблема только в бесплатных сервисах", "Это полезно для обучения ИИ"]),
            ("Что понимается под «предвзятостью (bias)» алгоритмов ИИ?", ["Быстрая работа алгоритма", "Систематическая несправедливость результатов алгоритма по отношению к некоторым группам", "Бесплатность алгоритма", "Открытый исходный код алгоритма"])],
        4: [("Если в общем чате онлайн-занятия возникло разногласие с преподавателем, как правильно поступить?", ["Возражать, печатая заглавными буквами", "Уважительно изложить мнение с аргументами или обратиться лично", "Выйти из чата", "Настроить других против преподавателя"]),
            ("Если вы стали свидетелем кибербуллинга (травли в интернете)…", ["Не обращать внимания", "Распространить сообщение дальше", "Поддержать пострадавшего и сообщить ответственному лицу", "Присоединиться к травле"]),
            ("Какая рекомендация верна при написании официального письма преподавателю?", ["Писать без темы и приветствия", "Указать чёткую тему, приветствие, краткое содержание и подпись", "Писать только эмодзи", "Писать повторно несколько раз ночью"]),
            ("Перед отправкой в групповой чат непроверенного сенсационного сообщения…", ["Нужно сразу распространить", "Нужно проверить источник", "Нужно отправить только друзьям", "Нужно распространить с комментарием"])],
        5: [("Какая рекомендация по цифровой гигиене верна?", ["Долго смотреть на экран перед сном", "Разделять время работы и отдыха, регулярно делать перерывы у экрана", "Всегда держать уведомления включёнными", "Пользоваться телефоном и во время еды"]),
            ("Что означает правило «20-20-20»?", ["Каждые 20 минут на 20 секунд смотреть вдаль на 20 футов (≈6 м)", "Писать 20 сообщений в день", "Спать 20 минут", "Удалить 20 приложений"]),
            ("Если время в соцсетях начинает мешать учёбе, какой шаг наиболее полезен?", ["Ничего не делать", "Установить лимит с помощью инструмента контроля экранного времени", "Учиться по ночам", "Зарегистрироваться в новой соцсети"]),
            ("Какой признак цифровой усталости (digital fatigue)?", ["Рассеянность внимания, усталость глаз, головная боль", "Снижение скорости интернета", "Быстрая разрядка телефона", "Появление новых приложений"])],
    },
    "en": {
        1: [("Which password is the most secure?", ["12345678", "Your name and year of birth", "A unique password of at least 12 characters with letters, digits and symbols", "One complex password for all sites"]),
            ("Why is two-factor authentication (2FA) needed?", ["To speed up the internet", "To protect the account even if the password is stolen", "To avoid remembering the password", "To turn off ads"]),
            ("Posting a classmate’s personal photo on social media without their consent…", ["Is allowed if the photo is nice", "Violates personal data protection and privacy rules", "Is allowed only in a closed group", "Is allowed only during class"]),
            ("You receive an e-mail link: “your account is blocked, enter your password”. What is the right action?", ["Open the link and enter the password", "Forward the e-mail to classmates", "Without opening the link, check via the official site or IT department", "Send the password in a reply"])],
        2: [("Do you need to cite the source when you restate an author’s idea in your own words (paraphrase)?", ["No, because the words were changed", "Yes, the author of the idea must be cited", "Only for direct quotations", "Only for books"]),
            ("Which of these is plagiarism?", ["Quoting in quotation marks with the source", "Adding text from the internet to your work without a source", "Writing your own ideas independently", "Consulting the teacher"]),
            ("Resubmitting your own earlier work in a new course without permission…", ["Is self-plagiarism", "Is always allowed", "Is allowed only in distance learning", "Has nothing to do with academic integrity"]),
            ("If the plagiarism checker shows a high similarity score, what is the best response?", ["Trick the system by replacing words with synonyms", "Format quotations correctly, cite sources and rework the text yourself", "Translate the work into another language", "Do nothing"])],
        3: [("What should you do when you use text generated by artificial intelligence (AI) in an assignment?", ["Submit it as your own work", "Follow the course/institution rules and disclose AI use", "Rewrite the AI text to hide it", "Tell only if the teacher asks"]),
            ("How should you treat scientific sources and figures given by an AI chatbot?", ["Always accept them as correct", "Verify them against original sources, since AI can “fabricate” information", "Trust only answers in English", "Never cite sources"]),
            ("If classmates’ personal data (names, phone numbers, grades) are entered into an AI tool…", ["There is no problem", "Privacy is violated: data are passed to a third party", "It is a problem only with free tools", "It is useful for training the AI"]),
            ("What is meant by “bias” in AI algorithms?", ["The algorithm runs fast", "Systematic unfairness of algorithm results towards certain groups", "The algorithm is free", "The algorithm is open-source"])],
        4: [("If you disagree with the teacher in the shared chat of an online class, what is the right way?", ["Object in capital letters", "State your view respectfully with arguments or contact the teacher personally", "Leave the chat", "Turn others against the teacher"]),
            ("If you witness cyberbullying…", ["Ignore it", "Spread the message further", "Support the victim and report it to the responsible person", "Join the bullying"]),
            ("Which advice is correct when writing a formal e-mail to a teacher?", ["Write without a subject or greeting", "Use a clear subject, a greeting, brief content and a signature", "Write only with emoji", "Send it repeatedly late at night"]),
            ("Before sending an unverified sensational message to a group chat…", ["Spread it immediately", "Check its source", "Send it only to friends", "Spread it with a comment"])],
        5: [("Which digital hygiene advice is correct?", ["Look at a screen for a long time before sleep", "Separate work and rest time and take regular screen breaks", "Always keep notifications on", "Use the phone during meals too"]),
            ("What does the “20-20-20” rule mean?", ["Every 20 minutes, look at something 20 feet (≈6 m) away for 20 seconds", "Write 20 messages a day", "Sleep for 20 minutes", "Delete 20 apps"]),
            ("If social media time starts to interfere with studying, what is the most useful step?", ["Do nothing", "Set a limit with a screen-time tool", "Study at night", "Sign up for a new social network"]),
            ("Which is a sign of digital fatigue?", ["Scattered attention, eye strain, headache", "Slower internet", "Phone battery draining fast", "New apps appearing"])],
    },
}

SURVEY = {
    "ru": {1: ["Я использую разные пароли для разных сервисов.", "Я не ввожу свои личные данные на незнакомых сайтах и в приложениях.", "Я регулярно проверяю настройки приватности в соцсетях."],
           2: ["Я указываю все источники, использованные в моих работах.", "Я не сдаю чужую работу как свою.", "На контрольных я не пользуюсь запрещённой помощью."],
           3: ["Я проверяю ответы ИИ по другим источникам.", "Если я использую ИИ в задании, я открыто это указываю.", "Я не ввожу в инструменты ИИ личную или конфиденциальную информацию."],
           4: ["В онлайн-общении я уважаю мнение других.", "Я не распространяю оскорбительные или непроверенные сообщения.", "В официальной переписке я соблюдаю правила этикета."],
           5: ["Я могу контролировать время, проводимое у экрана.", "Пользуясь цифровыми устройствами, я регулярно делаю перерывы.", "Соцсети не влияют отрицательно на моё настроение и учёбу."]},
    "en": {1: ["I use different passwords for different services.", "I do not enter my personal data on unknown websites and apps.", "I regularly check the privacy settings of my social media accounts."],
           2: ["I cite all sources used in my work.", "I do not submit other people’s work as my own.", "I do not use unauthorised help in tests."],
           3: ["I verify AI answers using other sources.", "If I use AI in an assignment, I disclose it openly.", "I do not enter personal or confidential information into AI tools."],
           4: ["I respect other people’s opinions in online communication.", "I do not spread offensive or unverified messages.", "I follow etiquette in formal correspondence."],
           5: ["I can control the time I spend in front of screens.", "I take regular breaks when using digital devices.", "Social media do not negatively affect my mood or studies."]},
}

LIKERT = {
    "ru": ["Совершенно не согласен", "Не согласен", "Нейтрально", "Согласен", "Полностью согласен"],
    "en": ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"],
}

SUS = {
    "ru": ["Думаю, что хотел(а) бы часто пользоваться этой платформой.", "Платформа неоправданно сложна.",
           "Думаю, что платформой легко пользоваться.", "Думаю, мне понадобится помощь технического специалиста, чтобы пользоваться платформой.",
           "Различные функции платформы хорошо интегрированы.", "В платформе слишком много несоответствий.",
           "Думаю, большинство людей очень быстро научатся пользоваться этой платформой.", "Пользоваться платформой очень неудобно.",
           "Я чувствовал(а) себя уверенно, пользуясь платформой.", "Мне пришлось многому научиться, прежде чем начать пользоваться платформой."],
    "en": ["I think that I would like to use this platform frequently.", "I found the platform unnecessarily complex.",
           "I thought the platform was easy to use.", "I think that I would need the support of a technical person to be able to use this platform.",
           "I found the various functions in this platform were well integrated.", "I thought there was too much inconsistency in this platform.",
           "I would imagine that most people would learn to use this platform very quickly.", "I found the platform very cumbersome to use.",
           "I felt very confident using the platform.", "I needed to learn a lot of things before I could get going with this platform."],
}

RECOMMENDATIONS = {
    "ru": {1: ("Микромодуль: персональные данные и безопасность аккаунта",
               ["Включите двухфакторную аутентификацию во всех важных аккаунтах (LMS, почта).", "Используйте отдельный пароль не менее 12 символов для каждого сервиса и менеджер паролей.",
                "Изучите признаки фишинга: торопящий текст, незнакомая ссылка, запрос пароля.", "Проверьте настройки приватности в соцсетях; не публикуйте чужие фото без согласия."]),
           2: ("Микромодуль: академическая честность и культура цитирования",
               ["Различайте цитату, парафраз и вывод; для каждого указывайте источник.", "Оформляйте список литературы в едином стиле (например, ГОСТ или APA).",
                "Самостоятельно проверьте отчёт антиплагиата и исправьте цитаты.", "Используя свою прежнюю работу, получите разрешение преподавателя и дайте ссылку."]),
           3: ("Микромодуль: ответственное использование искусственного интеллекта",
               ["Уточните правила использования ИИ по дисциплине (разрешено / запрещено).", "Указывайте участие ИИ кратким примечанием в конце задания.",
                "Проверяйте факты и источники, приведённые ИИ, по первоисточникам.", "Не вводите в инструменты ИИ личную или конфиденциальную информацию."]),
           4: ("Микромодуль: культура цифровой коммуникации (сетевой этикет)",
               ["В официальной переписке указывайте чёткую тему, приветствие и подпись.", "При разногласиях отвечайте на мнение, а не на личность; приводите аргументы.",
                "Заметив кибербуллинг, сообщите куратору или ответственному сотруднику.", "Проверяйте источник сообщения перед его распространением."]),
           5: ("Микромодуль: цифровое благополучие и гигиена",
               ["Используйте инструмент контроля экранного времени и установите дневной лимит.", "Соблюдайте правило «20-20-20» и делайте короткий двигательный перерыв каждый час.",
                "Ограничьте использование экрана за 1 час до сна.", "Во время учёбы отключайте уведомления."])},
    "en": {1: ("Micro-module: personal data and account security",
               ["Turn on two-factor authentication for all important accounts (LMS, e-mail).", "Use a separate password of at least 12 characters for each service and a password manager.",
                "Learn the signs of phishing: urgent wording, unknown links, password requests.", "Check social media privacy settings; do not post others’ photos without consent."]),
           2: ("Micro-module: academic integrity and citation culture",
               ["Distinguish quotation, paraphrase and conclusion; cite a source for each.", "Format the reference list in one style (e.g. GOST or APA).",
                "Review the plagiarism-check report yourself and fix the citations.", "If you reuse earlier work, get the teacher’s permission and cite it."]),
           3: ("Micro-module: responsible use of artificial intelligence",
               ["Find out the course rules on AI use (allowed / prohibited).", "Disclose AI use with a short note at the end of the assignment.",
                "Verify facts and sources given by AI against original sources.", "Do not enter personal or confidential information into AI tools."]),
           4: ("Micro-module: digital communication culture (netiquette)",
               ["Use a clear subject, a greeting and a signature in formal correspondence.", "In disagreements, respond to the idea, not the person; give arguments.",
                "If you notice cyberbullying, tell your tutor or the responsible staff member.", "Check the source of a message before sharing it."]),
           5: ("Micro-module: digital well-being and hygiene",
               ["Use a screen-time tool and set a daily limit.", "Follow the “20-20-20” rule and take a short movement break every hour.",
                "Limit screen use one hour before sleep.", "Turn off notifications while studying."])},
}

BIAS = {
    "dims": {"Fakultet": {"ru": "Факультет", "en": "Faculty"}, "Kurs": {"ru": "Курс", "en": "Year of study"},
             "Yo‘nalish": {"ru": "Направление", "en": "Programme"}},
    "flag": {"ru": "Выявлено систематическое различие: рекомендуется, чтобы человек проверил его причины (полнота данных, условия обучения, соответствие индикаторов).",
             "en": "A systematic difference was found: a person should check its causes (data completeness, learning conditions, indicator fit)."},
    "ok": {"ru": "Практически значимых систематических различий между группами не выявлено.",
           "en": "No practically significant systematic difference between groups was found."},
}

# ------------------------------------------------------------------ xato xabarlari (o‘zbekcha matn -> ru, en)
ERRORS = {
    'Google Sheets havolasini kiriting': ('Введите ссылку Google Sheets', 'Enter the Google Sheets link'),
    'Google Sheets havolasi noto‘g‘ri (docs.google.com/spreadsheets/d/… bo‘lishi kerak)': ('Неверная ссылка Google Sheets (должна быть docs.google.com/spreadsheets/d/…)', 'Invalid Google Sheets link (must be docs.google.com/spreadsheets/d/…)'),
    'Google jadval ochilmadi: uni «Havolaga ega har kim – ko‘ruvchi» qilib ulashing': ('Таблица Google не открылась: откройте доступ «Все, у кого есть ссылка – читатель»', 'The Google sheet could not be opened: share it as «Anyone with the link – Viewer»'),
    'Bu Talaba ID universitet ro‘yxatida topilmadi. ID ni tekshiring yoki dekanatga murojaat qiling.': ('Этот ID студента не найден в списке университета. Проверьте ID или обратитесь в деканат.', "This student ID is not on the university list. Check the ID or contact the dean's office."),
    'Faylda «Talaba ID» va «To‘liq ismi» ustunlari bo‘lishi kerak (HEMIS → Talabalar → Excel)': ('В файле должны быть столбцы «ID студента» и «ФИО» (HEMIS → Студенты → Excel)', 'The file must have «Student ID» and «Full name» columns (HEMIS → Students → Excel)'),
    'Test topilmadi': ('Тест не найден', 'Test not found'),
    'Testni faollashtirishdan oldin savollar qo‘shing': ('Добавьте вопросы перед открытием теста', 'Add questions before opening the test'),
    'Faylda birorta ham to‘g‘ri tuzilgan savol topilmadi. Namuna formatini tekshiring.': ('В файле не найдено ни одного правильно оформленного вопроса. Проверьте формат образца.', 'No correctly formatted questions found in the file. Check the sample format.'),
    'Bu test siz uchun ochiq emas': ('Этот тест вам недоступен', 'This test is not open to you'),
    'Urinishlar soni tugagan': ('Попытки исчерпаны', 'No attempts left'),
    'Testda savollar yo‘q': ('В тесте нет вопросов', 'The test has no questions'),
    'Urinish topilmadi': ('Попытка не найдена', 'Attempt not found'),
    'Savol matni bo‘sh': ('Текст вопроса пуст', 'Question text is empty'),
    'Variantlar soni 2 dan 8 gacha bo‘lishi kerak': ('Вариантов должно быть от 2 до 8', 'There must be 2 to 8 options'),
    'To‘g‘ri javobni belgilang': ('Отметьте правильный ответ', 'Mark the correct answer'),
    'Fayl turi qo‘llab-quvvatlanmaydi: .xlsx, .csv, .docx yoki .txt yuklang': ('Тип файла не поддерживается: загрузите .xlsx, .csv, .docx или .txt', 'File type not supported: upload .xlsx, .csv, .docx or .txt'),
    'Hisobingiz administrator tasdig‘ini kutmoqda. Tasdiqlangach kira olasiz.': ('Ваша учётная запись ожидает подтверждения администратора. После подтверждения вы сможете войти.', 'Your account is awaiting administrator approval. You can sign in once it is approved.'),
    'Ro‘yxatdan o‘tish hozircha yopiq. Administratorga murojaat qiling.': ('Регистрация пока закрыта. Обратитесь к администратору.', 'Registration is currently closed. Please contact the administrator.'),
    'Juda ko‘p urinish. 10 daqiqadan so‘ng qayta urinib ko‘ring.': ('Слишком много попыток. Повторите через 10 минут.', 'Too many attempts. Try again in 10 minutes.'),
    'Faqat talaba, o‘qituvchi yoki rahbariyat sifatida ro‘yxatdan o‘tish mumkin': ('Зарегистрироваться можно только как студент, преподаватель или руководство', 'You can only sign up as a student, teacher or management'),
    'Talaba uchun talaba raqami (ID) kerak – u psevdonimga aylantiriladi': ('Для студента нужен номер студента (ID) – он превращается в псевдоним', 'A student number (ID) is required for students – it is turned into a pseudonym'),
    'Guruhni ro‘yxatdan tanlang': ('Выберите группу из списка', 'Choose a group from the list'),
    'Bu talaba raqami bilan hisob allaqachon mavjud': ('Учётная запись с этим номером студента уже существует', 'An account with this student number already exists'),
    'Faqat tasdiq kutayotgan arizani o‘chirish mumkin. Faol hisobni bloklang.': ('Удалить можно только заявку, ожидающую подтверждения. Активную учётную запись заблокируйте.', 'Only a pending application can be deleted. Block an active account instead.'),
    "Tizimga kiring": ("Войдите в систему", "Please sign in"),
    "Sizning rolingiz uchun ruxsat yo‘q (T8)": ("Нет доступа для вашей роли (T8)", "Your role has no access (T8)"),
    "Juda ko‘p noto‘g‘ri urinish. 5 daqiqadan so‘ng qayta urinib ko‘ring.": ("Слишком много неудачных попыток. Повторите через 5 минут.", "Too many failed attempts. Try again in 5 minutes."),
    "Login yoki parol noto‘g‘ri": ("Неверный логин или пароль", "Incorrect login or password"),
    "Joriy parol noto‘g‘ri": ("Текущий пароль неверен", "Current password is incorrect"),
    "Parol kamida 8 belgidan iborat bo‘lishi kerak": ("Пароль должен содержать не менее 8 символов", "Password must be at least 8 characters"),
    "Parolda harf va raqam bo‘lishi kerak": ("Пароль должен содержать буквы и цифры", "Password must contain letters and digits"),
    "Hisobingiz talaba yozuviga bog‘lanmagan. Administratorga murojaat qiling.": ("Ваш аккаунт не связан с записью студента. Обратитесь к администратору.", "Your account is not linked to a student record. Contact the administrator."),
    "Natijalar saqlanishi uchun avval rozilik bering (T2)": ("Чтобы сохранить результаты, сначала дайте согласие (T2)", "Give consent first so that results can be saved (T2)"),
    "Barcha 5 tamoyil bo‘yicha javoblar kerak": ("Нужны ответы по всем 5 принципам", "Answers for all 5 principles are required"),
    "Bu guruh sizga biriktirilmagan": ("Эта группа вам не назначена", "This group is not assigned to you"),
    "Signal topilmadi": ("Сигнал не найден", "Signal not found"),
    "Noto‘g‘ri holat": ("Неверный статус", "Invalid status"),
    "Signalni yopish uchun qabul qilingan qaror/chorani yozing (T6 – inson qarori)": ("Чтобы закрыть сигнал, опишите принятое решение/меру (T6 – решение человека)", "To close the signal, describe the decision/action taken (T6 – human decision)"),
    "O‘lchov davri topilmadi. Administrator davr yaratishi kerak.": ("Период измерения не найден. Администратор должен создать период.", "Measurement period not found. The administrator must create one."),
    "Davr turi: boshlangich, oraliq yoki yakuniy": ("Тип периода: начальный, промежуточный или итоговый", "Period type: baseline, interim or final"),
    "Bunday nomli davr mavjud": ("Период с таким названием уже существует", "A period with this name already exists"),
    "Fayl muddati o‘tgan, qayta yuklang": ("Срок действия файла истёк, загрузите снова", "The upload expired, please upload again"),
    "Noto‘g‘ri rol": ("Неверная роль", "Invalid role"),
    "Talaba uchun talaba raqami (ID) kerak – u psevdonimga aylantiriladi": ("Для студента нужен номер студента (ID) – он будет преобразован в псевдоним", "A student number (ID) is required – it will be converted into a pseudonym"),
    "Bunday login mavjud": ("Такой логин уже существует", "This login already exists"),
    "Foydalanuvchi topilmadi": ("Пользователь не найден", "User not found"),
    "Test qaysi guruh(lar) uchun ekanini tanlang": ("Выберите группу(ы), для которых предназначен тест", "Select the group(s) this test is for"),
    "O‘zingizni bloklay olmaysiz": ("Нельзя заблокировать самого себя", "You cannot block yourself"),
    "Anonimlik chegarasi 5 dan kam bo‘lmasligi kerak (T4)": ("Порог анонимности не может быть меньше 5 (T4)", "The anonymity threshold cannot be below 5 (T4)"),
    "Signal chegarasi 0 va 1 oralig‘ida bo‘lishi kerak": ("Порог сигнала должен быть между 0 и 1", "The signal threshold must be between 0 and 1"),
    "Saqlash muddati kamida 30 kun": ("Срок хранения – не менее 30 дней", "Retention period must be at least 30 days"),
    "Bazada ma’lumot bor. Avval tozalang.": ("В базе есть данные. Сначала очистите её.", "The database contains data. Clear it first."),
    "Noma’lum amal": ("Неизвестное действие", "Unknown action"),
    "API kaliti noto‘g‘ri": ("Неверный API-ключ", "Invalid API key"),
    "Format: csv yoki xlsx": ("Формат: csv или xlsx", "Format: csv or xlsx"),
    "So‘rov rad etildi (CSRF himoyasi)": ("Запрос отклонён (защита CSRF)", "Request rejected (CSRF protection)"),
    "Talaba identifikatori ustuni tanlanmagan": ("Не выбран столбец идентификатора студента", "Student ID column not selected"),
    "Kamida bitta indikator ustuni tanlanishi kerak": ("Нужно выбрать хотя бы один столбец индикатора", "Select at least one indicator column"),
    "Faylda sarlavha va kamida bitta qator bo‘lishi kerak": ("Файл должен содержать заголовок и хотя бы одну строку", "The file must contain a header and at least one row"),
    "Fayl hajmi 10 MB dan oshmasligi kerak": ("Размер файла не должен превышать 10 МБ", "File size must not exceed 10 MB"),
    "Matritsa teskari-simmetrik bo‘lishi kerak (a_ji = 1/a_ij)": ("Матрица должна быть обратно-симметричной (a_ji = 1/a_ij)", "The matrix must be reciprocal (a_ji = 1/a_ij)"),
    "SUS: 10 ta javob (1–5) kerak": ("SUS: нужно 10 ответов (1–5)", "SUS: 10 answers (1–5) are required"),
}
PREFIX_ERRORS = {
    "Google jadvalni o‘qib bo‘lmadi": ("Не удалось прочитать таблицу Google", "Could not read the Google sheet"),
    "Vaznlar yig‘indisi 1 ga teng bo‘lishi kerak": ("Сумма весов должна быть равна 1", "Weights must sum to 1"),
    "Muvofiqlik nisbati CR": ("Отношение согласованности CR ≥ 0,10: пересмотрите оценки", "Consistency ratio CR ≥ 0.10: revise the judgements"),
    "Faylni o‘qib bo‘lmadi": ("Не удалось прочитать файл", "Could not read the file"),
}


def tr_error(msg: str, lang: str) -> str:
    if lang == "uz" or not isinstance(msg, str):
        return msg
    i = 0 if lang == "ru" else 1
    if msg in ERRORS:
        return ERRORS[msg][i]
    for p, v in PREFIX_ERRORS.items():
        if msg.startswith(p):
            return v[i]
    return msg


# ------------------------------------------------------------------ yordamchi funksiyalar
def principles(lang: str):
    from .rei import PRINCIPLES as P
    if lang == "uz":
        return P
    return [{**p, "name": PRINCIPLES[lang][i][0], "short": PRINCIPLES[lang][i][1]} for i, p in enumerate(P)]


def indicators(lang: str):
    from .rei import INDICATORS as I
    out = []
    for i in I:
        d = dict(i.__dict__)
        if lang != "uz":
            d["title"], d["purpose"] = INDICATORS[lang][i.code]
        out.append(d)
    return out


def sources(lang: str):
    from .rei import SOURCES as S
    return S if lang == "uz" else SOURCES[lang]


def constraints(base: list, lang: str):
    if lang == "uz":
        return [{"code": c, "name": n, "impl": i} for c, n, i in base]
    return [{"code": c, "name": CONSTRAINTS[lang][k][0], "impl": CONSTRAINTS[lang][k][1]} for k, (c, _, _) in enumerate(base)]


def consent_text(base: str, lang: str):
    return base if lang == "uz" else CONSENT_TEXT[lang]


def public_test(lang: str):
    from . import instruments as INS
    if lang == "uz":
        return INS.public_test()
    return {k: [{"q": q, "o": o} for q, o in TEST[lang][k]] for k in TEST[lang]}


def survey(lang: str):
    from . import instruments as INS
    return INS.SURVEY if lang == "uz" else SURVEY[lang]


def likert(lang: str):
    from . import instruments as INS
    return INS.LIKERT if lang == "uz" else LIKERT[lang]


def sus(lang: str):
    from . import instruments as INS
    return INS.SUS if lang == "uz" else SUS[lang]


def recommendation(k: int, lang: str):
    from . import instruments as INS
    if lang == "uz":
        return INS.RECOMMENDATIONS[k]
    t, tips = RECOMMENDATIONS[lang][k]
    return {"title": t, "tips": tips}


def recommendations(lang: str):
    return {k: recommendation(k, lang) for k in range(1, 6)}


def bias(res: dict, lang: str):
    if lang == "uz":
        return res
    for d in res["dimensions"]:
        d["dimension_key"] = d["dimension"]
        d["dimension"] = BIAS["dims"].get(d["dimension"], {}).get(lang, d["dimension"])
        d["note"] = BIAS["flag" if d["flag"] else "ok"][lang]
    return res


import re as _re

_ROW_ERR = [
    (_re.compile(r"^identifikator bo‘sh$"), {"ru": "пустой идентификатор", "en": "empty identifier"}),
    (_re.compile(r"^(\S+)=(\S+) ruxsat etilgan oraliqdan tashqarida (.+)$"),
     {"ru": r"\1=\2 вне допустимого диапазона \3", "en": r"\1=\2 is outside the allowed range \3"}),
]


def tr_row_error(msg: str, lang: str) -> str:
    if lang == "uz":
        return msg
    for rx, rep in _ROW_ERR:
        if rx.match(msg):
            return rx.sub(rep[lang], msg)
    return msg


REPORT = {
    "uz": {"cols": ["Kesim", "Nomi", "n", "REI", "Daraja"], "hidden": "yashirilgan (T4)",
           "levels": {"yuqori": "Yuqori", "orta": "O‘rta", "past": "Past", "na": "Ma’lumot yetarli emas"},
           "blocks": {"Jami": "Jami", "Barcha talabalar": "Barcha talabalar", "Fakultet": "Fakultet", "Yo‘nalish": "Yo‘nalish", "Kurs": "Kurs", "Guruh": "Guruh"}},
    "ru": {"cols": ["Срез", "Название", "n", "REI", "Уровень"], "hidden": "скрыто (T4)",
           "levels": {"yuqori": "Высокий", "orta": "Средний", "past": "Низкий", "na": "Недостаточно данных"},
           "blocks": {"Jami": "Итого", "Barcha talabalar": "Все студенты", "Fakultet": "Факультет", "Yo‘nalish": "Направление", "Kurs": "Курс", "Guruh": "Группа"}},
    "en": {"cols": ["Breakdown", "Name", "n", "REI", "Level"], "hidden": "hidden (T4)",
           "levels": {"yuqori": "High", "orta": "Medium", "past": "Low", "na": "Insufficient data"},
           "blocks": {"Jami": "Total", "Barcha talabalar": "All students", "Fakultet": "Faculty", "Yo‘nalish": "Programme", "Kurs": "Year", "Guruh": "Group"}},
}
