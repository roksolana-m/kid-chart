# Kid Chart

Репо: https://github.com/roksolana-m/kid-chart · Сайт: https://roksolana-m.github.io/kid-chart/

Сімейний нотатник здоров'я дітей: профілі, стрічка подій (симптоми з фото, візити, ліки, вітаміни), нагадування про прийоми й екран «Показати лікарю» зі зведенням змін за вибраний період.

**Для кого:** мами й тати 25–45, особливо батьки дітей із хронічними станами.
**Головне:** записати подію за 2–3 дотики однією рукою, а лікарю показати все за 30 секунд.

- Mobile-first PWA · Next.js + TypeScript + Tailwind · Vercel
- Дані тільки на пристрої (IndexedDB), фото не потрапляють у галерею
- Щоденник, а не лікар: жодних діагнозів і порад щодо доз
- Демо містить тільки вигадані дані

## Індекс артефактів

| Артефакт | Що це |
|---|---|
| [CLAUDE.md](./CLAUDE.md) | Повний бриф і правила роботи з репо |
| [index.html](./index.html) · [на сайті](https://roksolana-m.github.io/kid-chart/) | Стартова сторінка з навігатором |
| [_nav/tree.js](./_nav/tree.js) | Дерево сторінок, реєстр для навігатора |
| [_nav/nav.js](./_nav/nav.js) · [_nav/nav.css](./_nav/nav.css) | Скрипт і стилі бокового меню |
| [research/research.md](./research/research.md) | **Зведення дослідження:** конкуренти, бенчмарк, патерни, гіпотези |
| [research/research.html](./research/research.html) · [на сайті](https://roksolana-m.github.io/kid-chart/research/research.html) | Те саме зведення односторінковою HTML-сторінкою з таблицями й скрінами |
| [research/notes/03-competitors.md](./research/notes/03-competitors.md) | Конкуренти: хард, софт, аспіраційні |
| [research/notes/04-matrix.md](./research/notes/04-matrix.md) | Матриця 5 конкурентів за осями задачі |
| [research/notes/05-benchmark.md](./research/notes/05-benchmark.md) | Бенчмарк виміру «Зведення змін для лікаря» |
| [research/notes/06-patterns.md](./research/notes/06-patterns.md) | 5 UX-патернів ключової задачі і вибір для MVP |
| [research/screens/](./research/screens/) | Скріни публічних сторінок конкурентів (`04-*.png`) |
| [personas.md](./personas.md) | **Персони:** P1 «Щоденне лікування» (primary), P2, P3 з позначками даних і [?] |
| [jtbd.md](./jtbd.md) | **Jobs to be Done:** main job, related, emotional і social jobs, гіпотези, JTBD-матриця, ядро MVP |
| [personas.html](./personas.html) · [на сайті](https://roksolana-m.github.io/kid-chart/personas.html) | Персони, ієрархія jobs і матриця однією HTML-сторінкою |
| [sitemap.md](./sitemap.md) | **Карта екранів:** сутності, реєстр екранів зі станами, навігація, матриця трасування |
| [flows.md](./flows.md) | **Маршрути:** user flows main job і R1–R3 у Mermaid, з розвилками, станами й тупиками |
| [architecture.html](./architecture.html) · [на сайті](https://roksolana-m.github.io/kid-chart/architecture.html) | sitemap і flows однією сторінкою, діаграми із зумом і підсвіткою шляхів |
| [ia.html](./ia.html) · [на сайті](https://roksolana-m.github.io/kid-chart/ia.html) | **Знімок IA:** sitemap деревом, усі flows у Mermaid, матриця трасування з підсвіченими сиротами |
